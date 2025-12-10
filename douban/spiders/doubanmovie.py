
import scrapy, sys, os

path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(path)
from douban.items import DoubanItem

class DoubamovieSpider(scrapy.Spider):
    name = "doubanmovie"
    allowed_domains = ["movie.douban.com"]
    offset = 0
    url = "https://movie.douban.com/top250?start="
    start_urls = (url + str(offset), )

    def parse(self, response):
        movies = response.xpath("//div[@class='info']")
        self.logger.info(f"解析到 {len(movies)} 部电影")
        for each in movies:
            item = DoubanItem()
            # 电影标题
            # // *[ @ id = "content"] / div / div[1] / ol / li[1] / div / div[2] / div[1] / a / span[1]
            item['title'] = each.xpath(".//span[@class='title'][1]/text()").extract()[0]
            # # 电影信息
            item['bd'] = each.xpath(".//div[@class='bd']/p/text()").extract()[0]
            # # 豆瓣评分
            item['star'] = each.xpath(".//span[@class='rating_num']/text()").extract()[0]
            # 脍炙人口的一句话
            quote = each.xpath(".//p[@class='quote']/span/text()").extract()

            if len(quote) != 0:
                item['quote'] = quote[0]
            self.logger.info(item)
            yield item

        if self.offset < 225:
            self.offset += 25

            yield scrapy.Request(self.url + str(self.offset), callback=self.parse)