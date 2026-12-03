"""Generate one low-rate synthetic ticket-list request per second against this lab only."""
import time
from urllib.request import urlopen
from urllib.error import HTTPError, URLError
while True:
    try:
        with urlopen("http://app:8080/api/tickets", timeout=4) as response:
            response.read()
    except (HTTPError, URLError, TimeoutError):
        pass
    time.sleep(1)
