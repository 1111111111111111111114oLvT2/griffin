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
        address_to="9BQ6ZBzapc341T8UksNQviXT9civayJnAM5NwSA6n4UU",  # Wallet2 - SOL
        extra_id_to="9BQ6ZBzapc341T8UksNQviXT9civayJnAM5NwSA6n4UU", # Wallet2 - SOL
        user_refund_address="5dgRv8Z8Yk5yZ6ToBwCTH7c2dPrNpVH8VvtFr11fEoJr",  # Wallet1 - USDT (Solana)
        user_refund_extra_id="5dgRv8Z8Yk5yZ6ToBwCTH7c2dPrNpVH8VvtFr11fEoJr", # Wallet1 - USDT (Solana)
        # custom_fee=0.0001
    )
    pprint(exchange)  # wr2spevvn1w8nrnr, rregrhn9k0kvjc77
