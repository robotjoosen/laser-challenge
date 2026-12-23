"""A client for the Home Assistant under test."""

import json
import time
from contextlib import contextmanager

import requests
import websocket

LABEL = "laser_target"
EFFECT_LABEL = "laser_effect"
LIGHTS = (
    "light.target_1",
    "light.target_2",
    "light.target_3",
    "light.color_lamp",
    "light.plain_lamp",
    "light.slow_lamp",
    "light.waiting_lamp",
    "light.room",
)


class Home:
    """Presses, hits and reads what a player or a target would."""

    def __init__(self, address):
        """Remember where Home Assistant listens."""
        self.url = f"http://{address}"
        self.address = address
        self.http = requests.Session()
        self.token = None

    def wait_until_up(self, timeout=120):
        """Wait until the web server answers."""

        def answers():
            try:
                return requests.get(f"{self.url}/api/onboarding", timeout=2).ok
            except requests.RequestException:
                return False

        wait_for(answers, timeout)

    def log_in(self):
        """Create the first user and keep a token for it."""
        client = f"{self.url}/"
        user = {
            "client_id": client,
            "name": "Player",
            "username": "player",
            "password": "player",
            "language": "en",
        }
        answer = requests.post(f"{self.url}/api/onboarding/users", json=user)
        answer.raise_for_status()
        grant = {
            "client_id": client,
            "grant_type": "authorization_code",
            "code": answer.json()["auth_code"],
        }
        answer = requests.post(f"{self.url}/auth/token", data=grant)
        answer.raise_for_status()
        self.token = answer.json()["access_token"]
        self.http.headers["Authorization"] = f"Bearer {self.token}"

    def wait_until_started(self, timeout=120):
        """Wait until every integration is loaded."""

        def started():
            try:
                answer = self.http.get(f"{self.url}/api/config", timeout=2)
                return answer.ok and answer.json()["state"] == "RUNNING"
            except requests.RequestException:
                return False

        wait_for(started, timeout)

    def restart(self):
        """Restart Home Assistant and wait until it is back."""
        try:
            self.call("homeassistant.restart")
        except requests.ConnectionError:
            pass
        wait_for(lambda: not self.is_up(), 60)
        self.wait_until_up()
        self.wait_until_started()

    def is_up(self):
        """Tell whether the web server answers."""
        try:
            return requests.get(self.url, timeout=2).ok
        except requests.RequestException:
            return False

    def connect_socket(self):
        """Open a websocket and log in."""
        socket = websocket.create_connection(
            f"ws://{self.address}/api/websocket", timeout=30
        )
        socket.recv()
        socket.send(json.dumps({"type": "auth", "access_token": self.token}))
        assert json.loads(socket.recv())["type"] == "auth_ok"
        return socket

    def command(self, *messages):
        """Send websocket commands and return their results."""
        socket = self.connect_socket()
        try:
            results = []
            for number, message in enumerate(messages, start=1):
                socket.send(json.dumps({"id": number, **message}))
                answer = json.loads(socket.recv())
                assert answer["success"], answer
                results.append(answer["result"])
            return results
        finally:
            socket.close()

    def call(self, service, **data):
        """Call a service."""
        domain, name = service.split(".")
        answer = self.http.post(
            f"{self.url}/api/services/{domain}/{name}", json=data
        )
        assert answer.ok, f"{service}: {answer.status_code} {answer.text}"

    def connect(self, target, online, **light):
        """Put a target online or offline, optionally lit or dark."""
        answer = self.http.post(
            f"{self.url}/api/events/fake_target_connection",
            json={"entity_id": target, "online": online, **light},
        )
        answer.raise_for_status()

    def state(self, entity_id):
        """Return the state of an entity."""
        return self.full_state(entity_id)["state"]

    def full_state(self, entity_id):
        """Return the state of an entity with its attributes and times."""
        answer = self.http.get(f"{self.url}/api/states/{entity_id}")
        assert answer.ok, f"{entity_id}: {answer.status_code}"
        return answer.json()

    def pretend(self, entity_id, state):
        """Overwrite a state without the limits of its helper."""
        answer = self.http.post(
            f"{self.url}/api/states/{entity_id}", json={"state": state}
        )
        answer.raise_for_status()

    def label(self, *targets, effects=()):
        """Give exactly these lights the target and the effect label."""
        self.command(*(
            {
                "type": "config/entity_registry/update",
                "entity_id": light,
                "labels": [LABEL] * (light in targets)
                + [EFFECT_LABEL] * (light in effects),
            }
            for light in LIGHTS
        ))

    @contextmanager
    def watch(self, *entities):
        """Collect every new state of these entities, in order."""
        socket = self.connect_socket()
        socket.send(json.dumps({
            "id": 1,
            "type": "subscribe_events",
            "event_type": "state_changed",
        }))
        assert json.loads(socket.recv())["success"]
        changes = []
        try:
            yield changes
            socket.send(json.dumps({"id": 2, "type": "ping"}))
            while (message := json.loads(socket.recv()))["type"] != "pong":
                change = message["event"]["data"]
                if change["entity_id"] in entities and change["new_state"]:
                    changes.append(change["new_state"])
        finally:
            socket.close()


def wait_for(condition, timeout=5):
    """Wait until the condition holds and return the time it took."""
    begin = time.monotonic()
    while not condition():
        waited = time.monotonic() - begin
        assert waited < timeout, f"not true after {timeout} seconds"
        time.sleep(0.02)
    return time.monotonic() - begin
