from flask import Flask, request, jsonify, session
import pymysql
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'replace_me_with_random_string'   # session 密钥

# ---------------- 数据库配置 ----------------
db_cfg = dict(
    host='localhost',
    user='root',
    password='123456',      # 你的 root 密码
    database='notesite',
    cursorclass=pymysql.cursors.DictCursor
)
conn = pymysql.connect(**db_cfg)

# ---------------- 测试连接 ----------------
@app.route('/test')
def test():
    with conn.cursor() as cur:
        cur.execute("SELECT 1 as num")
        result = cur.fetchone()
    return jsonify({'message': 'MySQL连接成功', 'result': result})

# ---------------- 注册接口 ----------------
@app.route('/register', methods=['POST'])
def register():
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '').strip()
    if not username or not password:
        return jsonify({'error': '用户名和密码不能为空'}), 400

    hashed = generate_password_hash(password)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users (username, password) VALUES (%s, %s)",
                (username, hashed)
            )
            conn.commit()
        return jsonify({'message': '注册成功'})
    except pymysql.err.IntegrityError:
        conn.rollback()
        return jsonify({'error': '用户名已存在'}), 400

# ---------------- 登录接口 ----------------
@app.route('/login', methods=['POST'])
def login():
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '').strip()
    if not username or not password:
        return jsonify({'error': '用户名和密码不能为空'}), 400

    with conn.cursor() as cur:
        cur.execute("SELECT id, password FROM users WHERE username = %s", (username,))
        user = cur.fetchone()

    if user is None or not check_password_hash(user['password'], password):
        return jsonify({'error': '用户名或密码错误'}), 401

    session['user_id'] = user['id']
    return jsonify({'message': '登录成功'})

# ---------------- 需要登录才能看的页面 ----------------
@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return jsonify({'error': '请先登录'}), 401
    return jsonify({'message': f"欢迎用户 {session['user_id']}"})

# ---------------- 退出登录 ----------------
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return jsonify({'message': '已退出登录'})

# ---------------- 写笔记（需登录） ----------------
@app.route('/note', methods=['POST'])
def create_note():
    if 'user_id' not in session:
        return jsonify({'error': '请先登录'}), 401

    content = request.form.get('content', '').strip()
    if not content:
        return jsonify({'error': '内容不能为空'}), 400

    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO notes (user_id, content) VALUES (%s, %s)",
            (session['user_id'], content)
        )
        conn.commit()
    return jsonify({'message': '笔记已保存'})

# ---------------- 查看我的所有笔记 ----------------
@app.route('/my_notes')
def my_notes():
    if 'user_id' not in session:
        return jsonify({'error': '请先登录'}), 401

    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, content, created_at FROM notes WHERE user_id = %s ORDER BY created_at DESC",
            (session['user_id'],)
        )
        rows = cur.fetchall()
    return jsonify({'notes': rows})

# ---------------- 启动 ----------------
if __name__ == '__main__':
    app.run(debug=True)