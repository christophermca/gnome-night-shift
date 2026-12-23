import logging


class Logger:
    def set_log_level(self, str):
        print("`set_log_level` will be available in a future release")
        # self.log
        pass

    def __init__(self):
        self.log = logging.getLogger(__name__)

    def warning(self, *args):
        self.log.warning(*args)

    def error(self, *args):
        self.log.error(*args)

    def info(self, *args):
        self.log.info(*args)

    def exception(self, *args):
        self.log.exception(*args)


logr = Logger()
