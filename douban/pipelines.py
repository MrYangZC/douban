# Define your item pipelines here
#
# Don't forget to add your pipeline to the ITEM_PIPELINES setting
# See: https://docs.scrapy.org/en/latest/topics/item-pipeline.html


# useful for handling different item types with a single interface
from itemadapter import ItemAdapter
import pymongo

class DoubanPipeline:

    def __init__(self, mongo_host, mongo_port, mongo_db, mongo_sheet):
        self.mongo_host = mongo_host
        self.mongo_port = mongo_port
        self.mongo_db = mongo_db
        self.mongo_sheet = mongo_sheet

    @classmethod
    def from_crawler(cls, crawler):
        # 从 settings 中安全读取配置
        return cls(
            mongo_host=crawler.settings.get('MONGODB_HOST', 'localhost'),
            mongo_port=crawler.settings.get('MONGODB_PORT', 27017),
            mongo_db=crawler.settings.get('MONGODB_DBNAME', 'Douban'),
            mongo_sheet=crawler.settings.get('MONGODB_SHEETNAME', 'doubanmovies')
        )

    def open_spider(self, spider):
        # 在爬虫启动时建立 MongoDB 连接
        self.client = pymongo.MongoClient(host=self.mongo_host, port=self.mongo_port)
        self.db = self.client[self.mongo_db]
        self.sheet = self.db[self.mongo_sheet]

    def close_spider(self, spider):
        # 爬虫结束时关闭连接
        self.client.close()

    def process_item(self, item, spider):
        # 将 item 转为字典并插入 MongoDB
        data = dict(item)
        self.sheet.insert_one(data)  # 注意：insert() 已弃用，改用 insert_one()
        return item