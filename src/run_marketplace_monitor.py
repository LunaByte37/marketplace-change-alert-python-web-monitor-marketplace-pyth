import os
from pathlib import Path

from marketplace_monitor import configured_client, run_once


def main() -> None:
    url = os.environ["MARKETPLACE_URL"]
    recipient = os.environ["ALERT_TO"]
    state = Path(os.environ.get("MARKETPLACE_STATE", "marketplace-state.json"))
    result = run_once(configured_client(), url, recipient, state)
    print("alert sent" if result.changed else "no change")


if __name__ == "__main__":
    main()
