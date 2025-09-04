from pprint import pprint
from src.settings import setup_logger
from ..simple_swap import SimpleSwapClient

logger = setup_logger(__name__)


if __name__ == "__main__":
    client = SimpleSwapClient()
    logger.info("SimpleSwap API client initialized")

    exchange = client.create_new_exchange(
        ticker_from="sol",
        network_from="sol",
        ticker_to="usdt",
        network_to="sol",
        amount="0.05",
        address_to="5dgRv8Z8Yk5yZ6ToBwCTH7c2dPrNpVH8VvtFr11fEoJr",  # Wallet1 - USDT (Solana)
        extra_id_to="5dgRv8Z8Yk5yZ6ToBwCTH7c2dPrNpVH8VvtFr11fEoJr",  # Wallet1 - USDT (Solana)
        user_refund_address="5dgRv8Z8Yk5yZ6ToBwCTH7c2dPrNpVH8VvtFr11fEoJr",  # Wallet1 - SOL
        user_refund_extra_id="5dgRv8Z8Yk5yZ6ToBwCTH7c2dPrNpVH8VvtFr11fEoJr",  # Wallet1 - SOL
        # custom_fee=0.0001
    )
    pprint(exchange)  # q0cl22svcvidiu8r
