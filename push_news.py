# -*- coding: utf-8 -*-
import requests
import json
import datetime
import os

# ============ 配置区域 ============
# 飞书Webhook（从安全角度建议放入Secrets，这里先直接填写测试）
FEISHU_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/e7c3f953-6aed-4051-b8eb-0a740af91c71"

# AI配置（可选） - 使用智谱AI（免费额度够用）
# 注册地址：https://open.bigmodel.cn/usercenter/apikeys
AI_API_KEY = os.getenv("AI_API_KEY", "")  # 后续会教如何设置

def fetch_news():
    """
    获取新闻 - 使用NewsAPI（免费版100次/天）
    注册地址：https://newsapi.org/
    """
    # 注意：这里使用免费新闻API
    # 免费版限制：100请求/天，延时新闻（非实时）
    # 如需实时新闻，建议手动搜索或使用付费源
    
    news_api_key = os.getenv("NEWS_API_KEY", "")
    
    if not news_api_key:
        # 如果没有API Key，使用模拟数据演示
        return get_demo_news()
    
    try:
        url = "https://newsapi.org/v2/everything"
        today = datetime.date.today().isoformat()
        
        # 搜索三个国家的新闻
        queries = [
            "India breaking news",
            "Nepal news today", 
            "Bhutan latest"
        ]
        
        all_news = []
        for query in queries:
            params = {
                'q': query,
                'from': today,
                'sortBy': 'publishedAt',
                'apiKey': news_api_key,
                'language': 'en',
                'pageSize': 3  # 每个国家取3条
            }
            
            resp = requests.get(url, params=params, timeout=10)
            data = resp.json()
            
            if data.get('status') == 'ok':
                for article in data.get('articles', []):
                    country = "🇮🇳 印度" if "India" in query else ("🇳🇵 尼泊尔" if "Nepal" in query else "🇧🇹 不丹")
                    all_news.append({
                        'country': country,
                        'title': article['title'],
                        'description': article['description'] or article['content'][:200] if article['content'] else "暂无摘要",
                        'url': article['url'],
                        'published': article['publishedAt'][:10],
                        'source': article['source']['name']
                    })
        
        return all_news[:6]  # 最多6条
        
    except Exception as e:
        print(f"获取新闻失败: {e}")
        return get_demo_news()

def get_demo_news():
    """演示数据，当API不可用时使用"""
    today = datetime.date.today().isoformat()
    return [
        {
            'country': '🇮🇳 印度',
            'title': '[演示] 今日印度科技板块上涨',
            'description': '这是演示数据。配置真实API后可获取实时新闻。',
            'url': 'https://news.google.com',
            'published': today,
            'source': '演示数据'
        },
        {
            'country': '🇳🇵 尼泊尔',
            'title': '[演示] 尼泊尔旅游业恢复良好',
            'description': '演示数据：登山季节即将来临，预订单增长。',
            'url': 'https://news.google.com',
            'published': today,
            'source': '演示数据'
        }
    ]

def ai_summarize(text):
    """
    使用智谱AI进行中文总结
    免费额度：100万 Tokens（足够用几个月）
    """
    if not AI_API_KEY:
        return "[AI总结未开启] 请在Secrets中配置AI_API_KEY"
    
    try:
        url = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
        headers = {
            "Authorization": f"Bearer {AI_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "glm-4-flash",  # 免费版模型
            "messages": [
                {
                    "role": "system",
                    "content": "你是一个新闻助手。请将以下新闻标题和描述用一句话总结成中文要点（50字以内），突出重点。"
                },
                {
                    "role": "user",
                    "content": text
                }
            ]
        }
        
        resp = requests.post(url, json=payload, headers=headers, timeout=30)
        result = resp.json()
        
        if 'choices' in result:
            return result['choices'][0]['message']['content']
        else:
            return f"[AI总结失败: {result.get('error', '未知错误')}]"
            
    except Exception as e:
        return f"[AI服务异常: {str(e)}]"

def generate_feishu_content(news_list):
    """生成飞书消息"""
    today = datetime.date.today()
    weekday = ["周一","周二","周三","周四","周五","周六","周日"][today.weekday()]
    
    lines = [
        f"## 📰 南亚三国突发新闻日报",
        f"**日期**: {today} {weekday} | **来源**: 自动化采集",
        f"**推送时间**: {datetime.datetime.now().strftime('%H:%M')}",
        "---",
        ""
    ]
    
    for idx, news in enumerate(news_list, 1):
        # 使用AI总结（如果配置了）
        summary = ""
        if AI_API_KEY:
            summary_text = f"{news['title']}. {news['description']}"
            summary = ai_summarize(summary_text)
        
        lines.append(f"**{idx}. {news['country']}** {news['title']}")
        lines.append(f"📅 时间: {news['published']} | 🏢 来源: {news['source']}")
        if summary and not summary.startswith("["):
            lines.append(f"🤖 AI摘要: {summary}")
        if news['description'] and news['description'] != "暂无摘要":
            lines.append(f"📝 摘要: {news['description'][:100]}...")
        lines.append(f"🔗 [查看原文]({news['url']})")
        lines.append("")
    
    return "\\n".join(lines)

def send_to_feishu(content):
    """发送飞书消息"""
    message = {
        "msg_type": "interactive",
        "card": {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {
                    "tag": "plain_text",
                    "content": f"📰 南亚三国新闻日报 {datetime.date.today()}"
                },
                "template": "blue"
            },
            "elements": [
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": content
                    }
                },
                {
                    "tag": "note",
                    "elements": [
                        {
                            "tag": "plain_text",
                            "content": "🤖 本消息由GitHub Actions自动生成 | ⏰ 每日20:00推送"
                        }
                    ]
                }
            ]
        }
    }
    
    resp = requests.post(
        FEISHU_WEBHOOK,
        json=message,
        headers={"Content-Type": "application/json"}
    )
    
    print(f"推送结果: {resp.status_code}, {resp.text}")
    return resp.status_code == 200

def main():
    print(f"🚀 开始执行新闻推送 - {datetime.datetime.now()}")
    
    # 获取新闻
    news = fetch_news()
    print(f"获取到 {len(news)} 条新闻")
    
    # 生成内容（包含AI总结）
    content = generate_feishu_content(news)
    
    # 推送飞书
    success = send_to_feishu(content)
    
    if success:
        print("✅ 推送成功")
    else:
        print("❌ 推送失败")
        exit(1)  # 失败时退出码非0，GitHub会显示执行失败

if __name__ == "__main__":
    main()
