import os
import time
import threading

import requests


class IBAuthHandler:
    """
    Handles authentication for the IB Client Portal REST API.

    IB auth works differently from a simple API key. It requires:
      1. A local CP Gateway (Java process) running on localhost:5000
      2. A browser-based login on first use (or OAuth 2.0 for server-to-server)
      3. A session "tickle" every 60s to stay authenticated
      4. Two session tiers: portal (read-only) and brokerage (trading + market data)

    How to start the CP Gateway:
        cd /path/to/clientportal.gw
        bin/run.sh root/conf.yaml   # Linux/Mac
        bin\\run.bat root\\conf.yaml  # Windows

    Environment variables required:
        IB_GATEWAY_HOST  (default: localhost)
        IB_GATEWAY_PORT  (default: 5000)
    """

    _TICKLE_INTERVAL = 55  # seconds — IB sessions expire after 60s of inactivity

    def __init__(self):
        host = os.environ.get("IB_GATEWAY_HOST", "localhost")
        port = os.environ.get("IB_GATEWAY_PORT", "5000")
        self._base_url = f"https://{host}:{port}/v1/api"
        self._session = requests.Session()
        self._session.verify = False  # CP Gateway uses a self-signed certificate
        self._tickle_thread: threading.Thread | None = None

    def get_headers(self) -> dict:
        # CP Gateway auth is session-based (cookie), not header-based.
        # The session cookie is managed automatically by requests.Session.
        return {}

    def get_base_url(self) -> str:
        return self._base_url

    def check_auth_status(self) -> bool:
        """Returns True if the gateway session is authenticated."""
        response = self._session.get(f"{self._base_url}/iserver/auth/status")
        if response.status_code != 200:
            return False
        return response.json().get("authenticated", False)

    def ensure_brokerage_session(self) -> None:
        """
        Upgrades the session to brokerage level, required for trading and market data.
        Must be called once before any trading operation.
        """
        # TODO: implement POST /iserver/reauthenticate if session expired
        response = self._session.post(f"{self._base_url}/iserver/auth/ssodh/init",
                                      json={"publish": True, "compete": True})
        if response.status_code != 200:
            raise RuntimeError(f"Failed to initiate brokerage session: {response.text}")

    def start_tickle(self) -> None:
        """Starts a background thread to keep the session alive."""
        self._tickle_thread = threading.Thread(target=self._tickle_loop, daemon=True)
        self._tickle_thread.start()

    def _tickle_loop(self) -> None:
        while True:
            time.sleep(self._TICKLE_INTERVAL)
            try:
                self._session.post(f"{self._base_url}/tickle")
            except Exception:
                pass
