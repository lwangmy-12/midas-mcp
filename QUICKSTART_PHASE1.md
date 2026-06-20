# Phase 1 Quick Start Guide

本指南帮助你快速开始Phase 1开发（无需MIDAS安装）。

## 前置要求

- **Python 3.12+**
- **Windows 10/11** (开发环境)
- **VS Code** (推荐)
- **Git**

## 安装步骤

### 1. 创建虚拟环境

```bash
# 进入项目目录
cd "D:\001 CMU\MCP\MIDAS\midas mcp"

# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境 (Windows)
.venv\Scripts\activate

# 确认Python版本
python --version  # 应该是 3.12+
```

### 2. 安装依赖

```bash
# 使用pip安装
pip install -r requirements.txt

# 或使用Poetry (如果已安装Poetry)
poetry install
```

### 3. 配置环境变量

```bash
# 复制环境配置模板
copy .env.example .env

# 编辑 .env 文件
notepad .env
```

修改 `.env` 内容：
```env
# Mock模式配置
USE_MOCK_MIDAS=true
MIDAS_API_URL=http://localhost:5001
MIDAS_API_KEY=test-key-123

# 其他保持默认即可
```

## 运行Mock服务器

### 方式1：直接运行

打开**第一个终端**：

```bash
# 激活虚拟环境
.venv\Scripts\activate

# 启动Mock MIDAS服务器
python tests/mocks/mock_midas_server.py
```

你会看到：
```
============================================================
Mock MIDAS Civil NX API Server
============================================================
Starting server on http://localhost:5001
...
```

保持这个终端运行！

### 方式2：后台运行 (可选)

```bash
# Windows后台运行
start /B python tests/mocks/mock_midas_server.py
```

## 测试连接

打开**第二个终端**：

```bash
# 激活虚拟环境
.venv\Scripts\activate

# 测试Mock服务器
python -c "import requests; print(requests.get('http://localhost:5001/health').json())"
```

应该看到：
```json
{
  "status": "healthy",
  "service": "Mock MIDAS Civil NX API",
  "version": "1.0.0-mock",
  "model_loaded": true
}
```

## 运行测试

### 测试Mock服务器

```bash
# 测试Mock服务器 (确保Mock服务器在运行)
pytest tests/mocks/test_mock_server.py -v
```

期望结果：所有测试通过 ✓

### 测试连接管理器

```bash
# 单元测试 (不需要Mock服务器)
pytest tests/unit/test_connection.py -v -m "not integration"

# 集成测试 (需要Mock服务器运行)
pytest tests/unit/test_connection.py -v -m integration
```

### 运行所有测试

```bash
# 运行所有测试
pytest tests/ -v

# 带覆盖率报告
pytest tests/ -v --cov=src/midas_mcp --cov-report=html

# 查看覆盖率报告
start htmlcov/index.html  # Windows
```

## 手动测试API

### 使用Python

创建测试文件 `test_manual.py`：

```python
from src.midas_mcp.midas.connection import MidasConnection

# 连接到Mock服务器
conn = MidasConnection(
    base_url="http://localhost:5001",
    api_key="test-key",
    mock_mode=True
)

# 使用context manager
with conn:
    # 1. 检查健康状态
    health = conn.get("/health")
    print("Health:", health)

    # 2. 创建节点
    nodes = {
        "Assign": {
            "1": {"X": 0, "Y": 0, "Z": 0},
            "2": {"X": 10, "Y": 0, "Z": 0},
            "3": {"X": 10, "Y": 10, "Z": 0}
        }
    }
    result = conn.put("/db/NODE", data=nodes)
    print("Create nodes:", result)

    # 3. 读取节点
    all_nodes = conn.get("/db/NODE")
    print("All nodes:", all_nodes)

    # 4. 获取模型信息
    model_info = conn.get_model_info()
    print("Model info:", model_info)
```

运行：
```bash
python test_manual.py
```

### 使用Postman/cURL

#### Health Check
```bash
curl http://localhost:5001/health
```

#### 创建节点
```bash
curl -X PUT http://localhost:5001/db/NODE \
  -H "MAPI-Key: test-key" \
  -H "Content-Type: application/json" \
  -d "{\"Assign\": {\"1\": {\"X\": 0, \"Y\": 0, \"Z\": 0}}}"
```

#### 读取节点
```bash
curl http://localhost:5001/db/NODE \
  -H "MAPI-Key: test-key"
```

## 开发工作流

### 典型开发流程

1. **启动Mock服务器**（第一个终端）
   ```bash
   python tests/mocks/mock_midas_server.py
   ```

2. **编写代码**（VS Code）
   - 编辑 `src/midas_mcp/` 中的文件
   - 保存自动格式化（如果配置了black）

3. **运行测试**（第二个终端）
   ```bash
   pytest tests/ -v
   ```

4. **调试** (如需要)
   - 在VS Code中设置断点
   - F5启动调试
   - 查看变量和调用栈

### 代码质量检查

```bash
# 格式化代码
black src/ tests/

# 检查代码规范
ruff check src/ tests/

# 类型检查
mypy src/
```

## VS Code配置

### 推荐扩展

1. Python (Microsoft)
2. Pylance
3. Python Test Explorer
4. Black Formatter
5. Ruff

### 配置 `.vscode/settings.json`

```json
{
  "python.defaultInterpreterPath": ".venv/Scripts/python.exe",
  "python.testing.pytestEnabled": true,
  "python.testing.pytestArgs": ["tests"],
  "python.formatting.provider": "black",
  "editor.formatOnSave": true,
  "python.linting.enabled": true,
  "python.linting.ruffEnabled": true
}
```

### 配置 `.vscode/launch.json`

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Python: Mock Server",
      "type": "python",
      "request": "launch",
      "program": "tests/mocks/mock_midas_server.py",
      "console": "integratedTerminal"
    },
    {
      "name": "Python: Current File",
      "type": "python",
      "request": "launch",
      "program": "${file}",
      "console": "integratedTerminal"
    },
    {
      "name": "Python: Pytest",
      "type": "python",
      "request": "launch",
      "module": "pytest",
      "args": ["tests/", "-v"],
      "console": "integratedTerminal"
    }
  ]
}
```

## 故障排除

### 问题1：Mock服务器无法启动

**错误**: `Address already in use`

**解决**:
```bash
# 查找占用端口5001的进程
netstat -ano | findstr :5001

# 结束进程 (替换<PID>为实际进程ID)
taskkill /PID <PID> /F
```

### 问题2：导入错误

**错误**: `ModuleNotFoundError: No module named 'src'`

**解决**:
```bash
# 确保在项目根目录
cd "D:\001 CMU\MCP\MIDAS\midas mcp"

# 设置PYTHONPATH
set PYTHONPATH=%CD%

# 或安装为可编辑包
pip install -e .
```

### 问题3：测试失败

**错误**: `Connection refused`

**解决**:
- 确保Mock服务器正在运行
- 检查端口是否正确 (5001)
- 检查防火墙设置

### 问题4：依赖安装失败

**错误**: 某个包安装失败

**解决**:
```bash
# 升级pip
python -m pip install --upgrade pip

# 单独安装失败的包
pip install <package-name> --verbose

# 检查Python版本
python --version  # 必须是3.12+
```

## 下一步

Phase 1.1完成后，继续到：

- **Phase 1.2**: 创建基础MCP服务器
- **Phase 1.3**: 完善MIDAS API包装器
- **Phase 1.4**: 建立测试基础设施

参见 `ROADMAP.md` 了解完整计划。

## 验证清单

在进入Phase 1.2之前，确认：

- ✅ Python 3.12+ 已安装
- ✅ 虚拟环境已创建并激活
- ✅ 所有依赖已安装 (`pip list` 检查)
- ✅ Mock服务器可以启动并响应
- ✅ 连接测试通过
- ✅ 可以手动创建/读取节点
- ✅ VS Code配置完成

全部完成？继续 Phase 1.2! 🚀

---

**Phase 1.1 完成时间**: 预计1-2小时
**下一阶段**: Phase 1.2 - MCP服务器基础
