import logging
import os

from sqlalchemy.exc import OperationalError

from kmportfolio_tracker import database
from kmportfolio_tracker.api import create_app
from kmportfolio_tracker.models import account, asset, portfolio, transaction  # noqa: F401

PORT = 8000

logger = logging.getLogger(__name__)


def configure_logging():
    logging.basicConfig(
        # log to a file so user screen not overloaded
        filename="app.log",
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        encoding="utf-8",
    )
    logging.getLogger("werkzeug").addHandler(logging.StreamHandler())


def main():
    configure_logging()
    logger.info("Portfolio Tracker application started")
    try:
        database.create_tables()
    except OperationalError:
        logger.exception("Could not connect to the database")
        print(
            "Could not connect to the database. "
            "Check that MySQL is running and your .env settings are correct."
        )
        return
    except KeyError as error:
        logger.exception("A required database setting is missing")
        print(f"Missing database setting: {error}. Check your .env file.")
        return
    # a missing key would otherwise surface later as a vague 500 on every price request
    if not os.environ.get("ALPHAVANTAGE_API_KEY"):
        logger.error("ALPHAVANTAGE_API_KEY is missing from the environment")
        print("Missing setting: 'ALPHAVANTAGE_API_KEY'. Check your .env file.")
        return
    # Keep debug off so the development debugger is not exposed.
    create_app().run(port=PORT, debug=False)


if __name__ == "__main__":
    main()
