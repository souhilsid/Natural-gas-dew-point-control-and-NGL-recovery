from __future__ import annotations

import logging.config

from dwsim_openlca.config import load_yaml


def configure_logging() -> None:
    logging.config.dictConfig(load_yaml("config/logging.yaml"))

