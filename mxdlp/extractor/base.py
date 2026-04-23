class BaseExtractor:
    def __init__(self, url):
        self.url = url

    def extract(self):
        raise NotImplementedError