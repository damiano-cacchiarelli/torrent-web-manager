import logging
import unittest

from uvicorn.logging import AccessFormatter

from src.console_logging import _AccessLogFilter


class ConsoleLoggingTests(unittest.TestCase):
    def test_dashboard_polling_and_untrusted_paths(self):
        def entry(path):
            return logging.LogRecord("uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
                                     ("127.0.0.1", "GET", path, "1.1", 200), None)

        self.assertFalse(_AccessLogFilter().filter(entry("/api/torrents?client_name=Studio")))
        record = entry("/api/SECRET?token=SECRET")
        self.assertTrue(_AccessLogFilter().filter(record))
        self.assertNotIn("SECRET", record.getMessage())

    def test_uvicorn_access_entry_omits_the_query(self):
        record = logging.LogRecord(
            "uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
            ("127.0.0.1:1234", "POST", "/api/torrents/add?magnet=magnet%3A%3Fxt%3Dprivate",
             "1.1", 503), None,
        )
        self.assertTrue(_AccessLogFilter().filter(record))
        output = AccessFormatter('%(client_addr)s - "%(request_line)s" %(status_code)s',
                                 use_colors=False).format(record)
        self.assertEqual(output, '127.0.0.1:1234 - "POST /api/torrents/add HTTP/1.1" 503 Service Unavailable')
