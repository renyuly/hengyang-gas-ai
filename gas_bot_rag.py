import os
import requests
import pandas as pd

API_KEY = os.environ.get('DEEPSEEK_API_KEY', '')
URL = "https://api.deepseek.com/chat/completions"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LABEL_FILE = os.path.join(BASE_DIR, "衡阳燃气客服AI标签体系表.xlsx")
LAW_FILE = os.path.join(BASE_DIR, "衡阳燃气客服AI应答依据表.xlsx")


class KnowledgeBase:
    def __init__(self):
        self.qa_pairs = []
        self.laws = []
        self.is_loaded = False

    def load_from_excel(self) -> bool:
        try:
            df_labels = pd.read_excel(LABEL_FILE, sheet_name=0, header=1)
            df_labels.columns = df_labels.columns.str.strip()
            qa_count = 0
            for _, row in df_labels.iterrows():
                question = self._safe_str(row, "用户常见问题")
                answer = self._safe_str(row, "标准化回答")
                label1 = self._safe_str(row, "一级标签")
                label2 = self._safe_str(row, "二级标签")
                source = self._safe_str(row, "回答来源/依据")
                if question and answer and len(question) > 2:
                    self.qa_pairs.append({
                        "label1": label1, "label2": label2,
                        "question": question, "answer": answer, "source": source
                    })
                    qa_count += 1
            print(f"✅ 加载问答对：{qa_count} 条")
        except Exception as e:
            print(f"❌ 读取标签体系表失败：{e}")
            return False

        try:
            df_laws = pd.read_excel(LAW_FILE, sheet_name=0, header=1)
            df_laws.columns = df_laws.columns.str.strip()
            for _, row in df_laws.iterrows():
                code = self._safe_str(row, "依据编码")
                name = self._safe_str(row, "依据名称")
                clause = self._safe_str(row, "具体条款号")
                content = self._safe_str(row, "核心内容摘要")
                if content and len(content) > 5:
                    self.laws.append({
                        "code": code, "name": name,
                        "clause": clause, "content": content
                    })
            print(f"✅ 加载法规：{len(self.laws)} 条")
        except Exception as e:
            print(f"⚠️ 读取应答依据表失败：{e}")

        self.is_loaded = len(self.qa_pairs) > 0
        return self.is_loaded

    def _safe_str(self, row, key: str) -> str:
        val = row.get(key, "")
        return "" if pd.isna(val) else str(val).strip()

    def get_knowledge_text(self) -> str:
        parts = ["=== 衡阳燃气业务问答知识库 ==="]
        for qa in self.qa_pairs:
            entry = f"【{qa['label1']} - {qa['label2']}】\n用户问：{qa['question']}\n回答：{qa['answer']}"
            if qa['source']:
                entry += f"\n依据：{qa['source']}"
            parts.append(entry)
        if self.laws:
            parts.append("\n=== 燃气相关法规依据 ===")
            for law in self.laws:
                if law['code']:
                    parts.append(f"【{law['code']}】{law['name']} {law['clause']}\n内容：{law['content']}")
        return "\n---\n".join(parts)


kb = KnowledgeBase()
if not kb.load_from_excel():
    print("❌ 知识库加载失败，请检查 Excel 文件是否存在")
else:
    print(f"📚 知识库就绪：{len(kb.qa_pairs)} 个问答对，{len(kb.laws)} 条法规")


def chat_with_ai(message, history):
    if not message or not message.strip():
        return "请输入有效问题。"

    if not kb.is_loaded:
        return "⚠️ 知识库未加载，请检查 Excel 文件是否存在。如需帮助请拨打 8677777。"

    if not API_KEY:
        return "⚠️ API密钥未配置，请在 Render 环境变量中设置 DEEPSEEK_API_KEY。"

    print(f"\n🔍 用户问题：{message}")

    msg_lower = message.lower().strip()

    # 转人工
    if any(kw in msg_lower for kw in ["转人工", "人工客服", "真人"]):
        return "好的，我马上为您转接人工客服！您也可以直接拨打 24 小时客服热线：📞 8677777"

    # 问候
    if any(kw in msg_lower for kw in ["你好", "您好", "在吗", "hi", "hello"]):
        return "您好！我是衡阳燃气AI客服助手，很高兴为您服务。请问有什么可以帮您的？"

    # 无关问题
    unrelated = ["天气", "温度", "下雨", "晴天", "股票", "股价", "新闻", "今天星期", "数学", "计算", "翻译"]
    for kw in unrelated:
        if kw in msg_lower:
            return "抱歉，我是衡阳燃气AI客服助手，只负责解答燃气相关的问题。如需查询天气、新闻或其他信息，建议您使用搜索引擎。"

    # 法规条款精确查询
    for law in kb.laws:
        if law['code'] and law['code'].lower() in msg_lower:
            return f"【{law['code']}】{law['name']} {law['clause']}\n\n{law['content']}"
        if law['clause'] and law['clause'] in msg_lower:
            return f"【{law['name']}】{law['clause']}\n\n{law['content']}"

    # 多轮上下文：追问"多少钱"时判断开户场景
    if any(kw in msg_lower for kw in ["多少钱", "费用", "收费", "价格", "要钱", "花多少"]):
        if history:
            for h in history[-3:]:
                if isinstance(h, dict):
                    content = h.get("content", "") if "content" in h else h.get("user", "")
                elif isinstance(h, list) and len(h) >= 1:
                    content = h[0] if isinstance(h[0], str) else ""
                else:
                    content = str(h)
                if "新装" in content or "开户" in content or "安装" in content:
                    return "新装开户的费用主要包括：①勘察设计费 ②施工安装费 ③材料费（管道、燃气表等）。具体费用需根据您家户型、管道长度等因素确定，建议您预约上门勘查后获取准确报价。您也可以拨打 8677777 咨询。"

    print("📡 调用 DeepSeek API...")

    system_prompt = f"""
你是一名专业的衡阳燃气AI客服代表。你的任务是基于下面的「知识库」回答用户问题。

【核心规则】
1. 知识库是唯一的信息来源，必须基于知识库内容回答
2. 如果知识库中有相关信息，用自然、友好的客服语言表达出来
3. 如果知识库中没有相关信息，回复："知识库中暂无此信息，建议您拨打8677777转人工客服咨询"
4. 严禁编造知识库中没有的内容
5. 回答要准确、简洁、友好
6. 如果用户追问，请结合对话上下文理解意图

【知识库开始】
{kb.get_knowledge_text()}
【知识库结束】
"""

    messages = [{"role": "system", "content": system_prompt}]

    if history:
        for h in history[-5:]:
            if isinstance(h, dict):
                if "role" in h and "content" in h:
                    messages.append(h)
                elif "user" in h:
                    messages.append({"role": "user", "content": h.get("user", "")})
                    if h.get("bot"):
                        messages.append({"role": "assistant", "content": h.get("bot", "")})
            elif isinstance(h, list) and len(h) >= 2:
                messages.append({"role": "user", "content": str(h[0])})
                if h[1]:
                    messages.append({"role": "assistant", "content": str(h[1])})

    messages.append({"role": "user", "content": message})

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    data = {
        "model": "deepseek-chat",
        "messages": messages,
        "temperature": 0.3,
        "max_tokens": 800
    }

    try:
        response = requests.post(URL, headers=headers, json=data, timeout=30)

        if response.status_code == 200:
            result = response.json()
            reply = result["choices"][0]["message"]["content"]
            print(f"✅ API 响应成功，长度：{len(reply)} 字符")
            return reply
        elif response.status_code == 401:
            return "⚠️ API密钥无效，请检查配置。如需帮助请拨打 8677777。"
        elif response.status_code == 402:
            return "⚠️ API账户余额不足，请联系管理员充值。如需帮助请拨打 8677777。"
        else:
            return f"⚠️ 系统繁忙（错误码：{response.status_code}），请稍后再试或拨打 8677777 转人工。"
    except requests.exceptions.Timeout:
        return "⏰ 请求超时，请稍后再试。如需紧急帮助请拨打 8677777。"
    except requests.exceptions.ConnectionError:
        return "🌐 网络连接异常，请检查网络。如需帮助请拨打 8677777。"
    except Exception as e:
        print(f"❌ API 调用异常：{e}")
        return f"系统异常，请稍后再试。如需紧急帮助请拨打 8677777。"