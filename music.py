import os
import requests
from urllib.parse import unquote
import time
from tqdm import tqdm

# ================== 配置项 ==================
BASE_URL = "https://www.myfreemp3.com.cn/"
SEARCH_KEYWORD = "请你抱抱我"
MAX_PAGES = 50  # 最多爬取页数
SAVE_DIR = "./downloaded_songs"

# 搜索请求头
SEARCH_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "X-Requested-With": "XMLHttpRequest",
    "Origin": "https://www.myfreemp3.com.cn",
    "Referer": "https://www.myfreemp3.com.cn/",
}

# 下载音频请求头（关键：带 Referer 防 403）
DOWNLOAD_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Referer": "https://music.163.com/",
    "Accept": "audio/webm,audio/ogg,audio/wav,audio/*;q=0.9,application/ogg;q=0.7,video/*;q=0.6,*/*;q=0.5"
}

# 伴奏/纯音乐关键词（小写匹配）
INSTRUMENTAL_KEYWORDS = {
    '伴奏', '纯音乐', '纯音', 'karaoke', 'instrumental',
    '伴唱', '消音', '无 vocals', 'no vocal', '背景音乐',
    'bgm', '演奏', '钢琴版', '吉他版', 'demo', '伴奏版',
    '现场版', 'live', 'remix', '混音', 'dj版', '电音'
}

# 创建保存目录
os.makedirs(SAVE_DIR, exist_ok=True)


def fetch_songs(page):
    """获取第 page 页的歌曲列表"""
    data = {
        "input": SEARCH_KEYWORD,
        "filter": "name",
        "page": str(page),
        "type": "netease"
    }
    try:
        resp = requests.post(BASE_URL, headers=SEARCH_HEADERS, data=data, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"⚠️ 请求第 {page} 页失败: {e}")
        return None


def safe_filename(name):
    """清理文件名中的非法字符，并限制长度"""
    invalid_chars = '<>:"/\\|?*'
    for ch in invalid_chars:
        name = name.replace(ch, '_')
    return name.strip()[:150]


def download_song(url, filename):
    """下载单首歌曲"""
    if not url or not isinstance(url, str) or not url.startswith("http"):
        return False

    filepath = os.path.join(SAVE_DIR, filename)

    try:
        resp = requests.get(url, headers=DOWNLOAD_HEADERS, stream=True, timeout=20)
        content_type = resp.headers.get('content-type', '').lower()
        status = resp.status_code

        if status == 200 and ('audio' in content_type or 'octet-stream' in content_type or 'mp3' in content_type):
            total_size = int(resp.headers.get('content-length', 0))
            if total_size < 10240:  # 小于 10KB 视为无效
                print(f"⚠️ 文件过小（{total_size}B），跳过: {filename}")
                return False

            with open(filepath, 'wb') as f, tqdm(
                    desc=filename,
                    total=total_size,
                    unit='B',
                    unit_scale=True,
                    unit_divisor=1024,
                    leave=False
            ) as bar:
                for chunk in resp.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        bar.update(len(chunk))
            return True
        else:
            print(f"❌ 无效响应: {url} | 状态码: {status} | 类型: {content_type}")
            return False

    except Exception as e:
        print(f"❌ 下载失败 {filename}: {e}")
        return False


def is_instrumental(title, author):
    """判断是否为伴奏/纯音乐"""
    text = (title + " " + author).lower()
    return any(kw in text for kw in INSTRUMENTAL_KEYWORDS)


def main():
    print(f"🔍 开始搜索关键词: {SEARCH_KEYWORD}")
    for page in range(1, MAX_PAGES + 1):
        print(f"\n📄 正在获取第 {page} 页...")
        result = fetch_songs(page)

        if not result or result.get("code") != 200:
            print(f"⚠️ 第 {page} 页无有效数据，停止翻页。")
            break

        songs = result.get("data", {}).get("list", [])
        if not songs:
            print("📭 本页无歌曲，结束。")
            break

        print(f"🎵 本页共 {len(songs)} 首歌曲")

        for song in songs:
            title = unquote(str(song.get("title", ""))).strip()
            author = unquote(str(song.get("author", ""))).strip()
            mp3_url = song.get("url")

            if not title or not author or not mp3_url:
                continue

            # 跳过伴奏/纯音乐
            if is_instrumental(title, author):
                print(f"🔇 跳过伴奏/纯音乐: {title} - {author}")
                continue

            filename = safe_filename(f"{title} - {author}.mp3")
            filepath = os.path.join(SAVE_DIR, filename)

            # 跳过已存在文件（仅一次判断）
            if os.path.exists(filepath):
                print(f"⏭️ 已存在，跳过: {filename}")
                continue

            print(f"⬇️ 尝试下载: {filename}")
            success = download_song(mp3_url, filename)
            if not success:
                print(f"🚫 跳过失效链接: {mp3_url}")
            else:
                time.sleep(0.8)  # 礼貌等待

    print("\n✅ 所有任务完成！文件保存在:", os.path.abspath(SAVE_DIR))


if __name__ == "__main__":
    main()