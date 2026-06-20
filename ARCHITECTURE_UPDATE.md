# Architecture Update - RESTful API Discovery

## 重要发现 (2024-06-20)

通过访问MIDAS官方文档，发现MIDAS Civil NX使用的是**RESTful HTTP API**，而不是传统的COM API。

## 架构变更

### 原架构假设（错误）
- 使用Windows COM API
- 需要pywin32
- Windows专属
- 单线程COM调用

### 实际架构（正确）
- 使用RESTful HTTP API
- JSON数据格式
- 跨平台支持
- HTTP请求/响应模式

## 更新的技术栈

### API通信层
```
Claude Code
    ↓ (MCP Protocol)
MCP Server
    ↓ (HTTP/JSON)
MIDAS Civil NX API Server (localhost:REST端口)
    ↓
MIDAS Civil NX Application
```

### Python依赖更新

**移除**:
- ~~pywin32~~ (不需要COM)

**新增**:
- `requests` 或 `httpx` - HTTP客户端
- `aiohttp` - 异步HTTP（可选）

**可选使用**:
- `midas-civil` - 官方Python库（可以参考，但我们自己实现MCP集成）

## API工作方式

### 连接方式
1. MIDAS Civil NX必须运行
2. MIDAS启动内置HTTP服务器（默认localhost）
3. Python通过HTTP请求通信
4. 使用API Key认证

### 典型API调用
```python
# 创建节点
import requests

url = "http://localhost:PORT/db/NODE"
headers = {"MAPI-Key": "your-api-key"}
data = {
    "Assign": {
        "1": {"X": 0, "Y": 0, "Z": 0}
    }
}

response = requests.put(url, json=data, headers=headers)
```

### API端点结构
- `/db/NODE` - 节点数据
- `/db/ELEM` - 单元数据
- `/db/MATL` - 材料数据
- `/db/SECT` - 截面数据
- `/db/LOAD` - 荷载数据
- `/view/` - 视图操作
- `/post/` - 后处理结果

## Mock开发策略

### 为什么需要Mock?
1. **无MIDAS也能开发** - 不需要安装MIDAS Civil NX
2. **快速测试** - Mock响应瞬间返回
3. **控制测试场景** - 可以模拟错误、超时等
4. **CI/CD友好** - 自动化测试不需要MIDAS

### Mock服务器实现

我们创建一个简单的HTTP服务器来模拟MIDAS API：

```python
# tests/mocks/mock_midas_server.py
from flask import Flask, request, jsonify

app = Flask(__name__)

# 模拟数据库
mock_db = {
    "NODE": {},
    "ELEM": {},
    "MATL": {},
    "SECT": {}
}

@app.route('/db/<table>', methods=['GET', 'PUT', 'POST', 'DELETE'])
def handle_db(table):
    """模拟数据库操作"""
    if request.method == 'PUT':
        data = request.json
        mock_db[table].update(data.get('Assign', {}))
        return jsonify({"status": "success"})

    elif request.method == 'GET':
        return jsonify(mock_db[table])

    # ... 其他方法
```

### 开发工作流

```
开发阶段：
    开发者编写代码 → Mock服务器 → 快速测试 ✓

集成阶段：
    相同代码 → 真实MIDAS API → 验证 ✓

生产阶段：
    用户环境 → 真实MIDAS Civil NX → 实际工作 ✓
```

## 更新的依赖列表

```txt
# API通信
requests>=2.31
httpx>=0.25  # 可选，支持async

# Mock服务器（仅开发/测试）
flask>=3.0
pytest-flask>=1.3

# 原有依赖保持不变
mcp>=0.9.0
pydantic>=2.0
...
```

## 配置更新

### .env 新增字段
```env
# MIDAS API Configuration
MIDAS_API_URL=http://localhost:1301  # MIDAS默认端口
MIDAS_API_KEY=your-api-key-here
MIDAS_API_TIMEOUT=30

# Mock模式（开发用）
USE_MOCK_MIDAS=true
MOCK_SERVER_PORT=5001
```

## 优势对比

| 方面 | COM API | RESTful API |
|------|---------|-------------|
| 平台 | Windows only | 跨平台 |
| 语言 | Python (pywin32) | 任意HTTP客户端 |
| Mock | 困难 | 容易 |
| 调试 | 复杂 | 简单（Postman等） |
| 异步 | 不支持 | 支持 |
| 性能 | 进程内 | HTTP开销 |

## 影响的文件

需要更新以下文件：

1. **requirements.txt** - 移除pywin32，添加requests/httpx
2. **src/midas_mcp/midas/connection.py** - HTTP客户端替代COM
3. **tests/mocks/** - 新增mock服务器
4. **conftest.py** - 添加mock服务器fixture

## 下一步行动

1. ✅ 更新依赖文件
2. 🔄 创建Mock MIDAS服务器
3. ⏳ 实现HTTP客户端包装器
4. ⏳ 编写测试（使用mock）
5. ⏳ 创建MCP服务器
6. ⏳ 等有MIDAS时，验证真实API

## 结论

这个发现是**好消息**！

✅ 更容易开发（HTTP比COM简单）
✅ 更容易测试（Mock服务器）
✅ 更好的跨平台支持
✅ 不需要MIDAS也能开发大部分功能

我们现在可以：
- 立即开始开发（使用Mock）
- 编写完整的测试套件
- 等有MIDAS时，无缝切换到真实API

---

**更新日期**: 2024-06-20
**发现人**: AI Assistant
**影响范围**: Phase 1-2 实现细节
**架构稳定性**: 核心架构不变，仅底层通信方式改变
