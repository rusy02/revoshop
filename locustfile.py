"""Locust load test for the RevoShop API.

Every simulated shopper repeats the same journey, in this order:
  1. GET  /products          list the catalogue
  2. GET  /products/<id>     open one product
  3. POST /orders            order that product (plus up to two others)
  4. GET  /orders/<id>       look at the order that was just created

The number of users follows RampUpShape: it starts with 50 users and adds 50 more every
30 seconds until it reaches 200 users, holds them for a minute, and then stops.

Setup (see the README):
  - create a dedicated load-test user and pass its id with LOADTEST_USER_ID
  - run the API with `flask run --no-debug`
  - run `LOADTEST_USER_ID=<id> locust -f locustfile.py` and open http://localhost:8089

Environment variables:
  LOADTEST_USER_ID  id of the user who places the orders (default 1)
  LOADTEST_HOST     address of the API (default http://127.0.0.1:5000)
  LOADTEST_RAMP     set to 0 to switch the ramp off (for a quick smoke test with -u and -r)
"""

import os
import random

from locust import HttpUser, LoadTestShape, SequentialTaskSet, between, task
from locust.exception import StopUser

USER_ID = int(os.getenv("LOADTEST_USER_ID", "1"))
HOST = os.getenv("LOADTEST_HOST", "http://127.0.0.1:5000")
PAYMENT_METHODS = ("bank_transfer", "qris", "e_wallet", "credit_card")


class ShopperJourney(SequentialTaskSet):
    """One shopper's visit. Locust runs the tasks in the order they are written, then starts over."""

    def on_start(self):
        self.product_ids = []
        self.selected_product_id = None
        self.order_id = None

        # Setup check: every order is placed for this user, so it has to exist.
        user_found = True
        with self.client.get(
            f"/users/{USER_ID}", name="GET /users/[id] (setup)", catch_response=True
        ) as response:
            if response.status_code != 200:
                user_found = False
                response.failure(
                    f"User {USER_ID} was not found. Create a load-test user and set LOADTEST_USER_ID."
                )
        if not user_found:
            raise StopUser()

    @task
    def list_products(self):
        with self.client.get(
            "/products", name="GET /products", catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(f"Expected 200, got {response.status_code}")
                return
            self.product_ids = [
                product["id"] for product in response.json() if product.get("is_active")
            ]
            if not self.product_ids:
                response.failure("The catalogue has no active products")

    @task
    def view_product(self):
        if not self.product_ids:
            self.interrupt()  # nothing to open: start the journey again
        self.selected_product_id = random.choice(self.product_ids)
        path = f"/products/{self.selected_product_id}"
        with self.client.get(
            path, name="GET /products/[id]", catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(f"Expected 200, got {response.status_code}")
            elif response.json().get("id") != self.selected_product_id:
                response.failure("The API returned a different product")

    @task
    def place_order(self):
        if not self.product_ids:
            self.interrupt()
        # The product the shopper just looked at is always in the order, with up to two more.
        others = [
            product_id
            for product_id in self.product_ids
            if product_id != self.selected_product_id
        ]
        chosen = [self.selected_product_id] + random.sample(
            others, k=min(len(others), random.randint(0, 2))
        )
        payload = {
            "user_id": USER_ID,
            "payment_method": random.choice(PAYMENT_METHODS),
            "items": [
                {"product_id": product_id, "quantity": random.randint(1, 3)}
                for product_id in chosen
            ],
        }
        with self.client.post(
            "/orders", json=payload, name="POST /orders", catch_response=True
        ) as response:
            if response.status_code != 201:
                self.order_id = None
                response.failure(
                    f"Expected 201, got {response.status_code}: {response.text[:200]}"
                )
            else:
                self.order_id = response.json()["id"]

    @task
    def view_order(self):
        if self.order_id is None:
            return  # the order was not created, so there is nothing to look at
        with self.client.get(
            f"/orders/{self.order_id}", name="GET /orders/[id]", catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(f"Expected 200, got {response.status_code}")
                return
            body = response.json()
            if body.get("id") != self.order_id:
                response.failure("The API returned a different order")
            elif not body.get("items"):
                response.failure("The order has no items")


class Shopper(HttpUser):
    host = HOST
    wait_time = between(1, 3)  # a shopper pauses 1 to 3 seconds between steps
    tasks = [ShopperJourney]


if os.getenv("LOADTEST_RAMP", "1") == "1":

    class RampUpShape(LoadTestShape):
        """50 users, then +50 every 30 seconds up to 200 users, hold for 60 seconds, then stop."""

        start_users = 50
        step_users = 50
        step_seconds = 30
        max_users = 200
        hold_seconds = 60
        spawn_rate = 10  # users started per second while the number of users grows

        def tick(self):
            run_time = self.get_run_time()
            steps_to_max = (self.max_users - self.start_users) // self.step_users
            if run_time > steps_to_max * self.step_seconds + self.hold_seconds:
                return None  # the test is finished
            users = min(
                self.start_users + int(run_time // self.step_seconds) * self.step_users,
                self.max_users,
            )
            return users, self.spawn_rate
