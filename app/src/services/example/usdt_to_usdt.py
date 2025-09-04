from pprint import pprint
from src.settings import setup_logger
from ..simple_swap import SimpleSwapClient

logger = setup_logger(__name__)


if __name__ == "__main__":
    client = SimpleSwapClient()
    logger.info("SimpleSwap API client initialized")

    exchange = client.create_new_exchange(
        ticker_from="usdt",
        network_from="sol",
        ticker_to="sol",
        network_to="sol",
        amount="10.80",
        address_to="5dgRv8Z8Yk5yZ6ToBwCTH7c2dPrNpVH8VvtFr11fEoJr",  # Wallet2 - USDT (Solana)
        extra_id_to="5dgRv8Z8Yk5yZ6ToBwCTH7c2dPrNpVH8VvtFr11fEoJr",
        user_refund_address="BLjpJvn887XWQNFrVW6fvKr2gFLRCv9Hk6DynVnC3zRP",  # Wallet1 - SOL
        user_refund_extra_id="BLjpJvn887XWQNFrVW6fvKr2gFLRCv9Hk6DynVnC3zRP",
        # custom_fee=0.0001
    )
    pprint(exchange)  # t2r7s90jij61on0q
