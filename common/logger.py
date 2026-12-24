import logging

def configure_logging(level=logging.WARNING):
    logging.basicConfig(
        level=level,
        format=r"[%(asctime)s] | %(levelname)-8s | %(name)s:%(lineno)d — %(message)s",
        datefmt=r"%Y-%m-%d %H:%M:%S"

    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)