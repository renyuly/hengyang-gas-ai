import os
import json
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from gas_bot_rag import kb, chat_with_ai

app = Flask(__name__)
CORS(app)

# 对话历史存储（内存存储，重启即清空）
conversation_history = {}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.json
    user_message = data.get('message', '').strip()
    session_id = data.get('session_id', 'default')

    if not user_message:
        return jsonify({'error': '请输入问题'}), 400

    if session_id not in conversation_history:
        conversation_history[session_id] = []

    history = conversation_history[session_id]

    try:
        ai_response = chat_with_ai(user_message, history)
        history.append({"role": "user", "content": user_message})
        history.append({"role": "assistant", "content": ai_response})
        if len(history) > 20:
            history = history[-20:]
        conversation_history[session_id] = history
        return jsonify({'response': ai_response, 'history': history})
    except Exception as e:
        print(f"❌ 聊天接口错误：{e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/history', methods=['GET'])
def get_history():
    session_id = request.args.get('session_id', 'default')
    history = conversation_history.get(session_id, [])
    return jsonify({'history': history})

@app.route('/api/clear', methods=['POST'])
def clear_history():
    data = request.json
    session_id = data.get('session_id', 'default')
    conversation_history[session_id] = []
    return jsonify({'success': True})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print("="*50)
    print("🚀 衡阳燃气AI助手")
    print(f"📚 知识库：{len(kb.qa_pairs)} 个问答对，{len(kb.laws)} 条法规")
    print("="*50)
    print(f"\n🌐 访问地址：http://0.0.0.0:{port}")
    print("="*50)
    app.run(debug=False, host='0.0.0.0', port=port)