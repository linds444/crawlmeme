"""Hard wall-clock limits for work inside a serverless request.

Vercel ends a function at 60 s and returns 504, discarding everything the run did. The engine keeps a scan near its
own budget, but a single RPC or market request can still overrun it on a bad day (seen on BNB and Robinhood radar
runs). run() waits for the work at most `timeout` seconds; past that the caller gets control back and moves on, so the
cron answers with what it finished instead of timing out as a whole. The late call keeps running on its daemon thread
and its result is dropped: on Vercel the instance is frozen when the response is sent, on a long-running server it
finishes in the background (the engine's own budget and request timeouts still bound it).
"""
import threading


class Overrun(Exception):
    """The work did not finish inside its wall-clock limit."""


def run(fn, timeout, name="bounded"):
    """fn() with a wall-clock limit → its result; raises Overrun past `timeout`, or fn's own exception."""
    box = {}
    done = threading.Event()

    def target():
        try:
            box["value"] = fn()
        except BaseException as e:   # handed to the caller below, never lost on the thread
            box["error"] = e
        finally:
            done.set()

    threading.Thread(target=target, daemon=True, name=name).start()
    if not done.wait(max(0.0, timeout)):
        raise Overrun(f"{name} still running after {timeout:.0f}s")
    if "error" in box:
        raise box["error"]
    return box.get("value")
