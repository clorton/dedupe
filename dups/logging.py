"""Shared logger configuration for the `dups` package.

Other modules in this package should import the pre-configured logger with:

```python
from .logging import logger
```

and log internal actions at `INFO` level or above.
"""

import logging

logger = logging.getLogger("dups")
logger.setLevel(logging.INFO)

if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    )
    logger.addHandler(_handler)
