# 智能图像编辑系统 - 结合深度学习与语言模型

这是一个以大语言模型为核心的交互式图像编辑系统，结合扩散模型和 GAN 图像生成技术，实现"打字说需求就能一键改图"的交互式编辑体验。

## 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        前端 (Vue 3)                               │
│  ┌─────────────┐  ┌─────────────┐  ┌────────────────────────┐ │
│  │  编辑器界面  │  │  任务历史   │  │      图像库管理        │ │
│  └─────────────┘  └─────────────┘  └────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FastAPI 后端服务                             │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │                        API 路由层                            │ │
│  └────────────────────────────────────────────────────────────┘ │
│                              │                                    │
│                              ▼                                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐ │
│  │  指令解析服务  │  │  任务调度器   │  │     图像编辑服务      │ │
│  │ (LLM Service)│  │(Task Scheduler)│  │  (Image Editor)     │ │
│  └──────────────┘  └──────────────┘  └──────────────────────┘ │
│                              │                                    │
│                              ▼                                    │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │                      核心模型层                              │ │
│  │  ┌──────────────┐  ┌──────────────────┐  ┌─────────────┐  │ │
│  │  │ 大语言模型    │  │   稳定扩散模型     │  │  GAN 超分模型 │  │ │
│  │  │ (GPT-4等)    │  │ (Stable Diffusion)│  │(RealESRGAN) │  │ │
│  │  └──────────────┘  └──────────────────┘  └─────────────┘  │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

## 核心功能

### 1. 指令解析模块 (LLM Service)
- 支持 OpenAI GPT 系列模型
- 自动理解用户的自然语言描述
- 智能拆分全局调整和局部编辑操作
- 支持规则解析作为备用方案

### 2. 任务调度模块 (Task Scheduler)
- 异步任务队列管理
- 多操作优先级排序
- 实时进度追踪
- 任务历史记录

### 3. 图像编辑模块 (Image Editor)
- **全局调整**：亮度、对比度、色彩、风格转换
- **局部编辑**：Inpainting（添加/删除元素）
- **风格迁移**：油画、水彩、卡通、赛博朋克等风格
- **图像放大**：GAN 超分辨率 (RealESRGAN)
- **降噪优化**：OpenCV + GAN 联合优化

### 4. 前端操作界面
- 直观的图像预览和编辑界面
- 支持撤销/重做操作
- 实时进度显示
- 快速模板功能
- 任务历史和图像库管理

## 项目结构

```
.
├── backend/                          # 后端 Python 服务
│   ├── app/
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   └── routes.py            # API 路由定义
│   │   ├── config/
│   │   │   ├── __init__.py
│   │   │   └── settings.py          # 配置管理
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   └── schemas.py           # Pydantic 数据模型
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── llm_service.py       # 大语言模型服务
│   │   │   ├── task_scheduler.py    # 任务调度器
│   │   │   ├── image_editor.py      # 图像编辑服务
│   │   │   └── gan_upscaler.py      # GAN 超分模块
│   │   ├── utils/
│   │   │   ├── __init__.py
│   │   │   └── helpers.py           # 工具函数
│   │   └── __init__.py
│   ├── main.py                       # 应用入口
│   ├── requirements.txt              # Python 依赖
│   └── .env.example                  # 环境变量示例
│
├── frontend/                         # 前端 Vue 应用
│   ├── src/
│   │   ├── api/
│   │   │   └── index.js             # API 封装
│   │   ├── assets/
│   │   │   └── styles/
│   │   │       └── main.scss        # 全局样式
│   │   ├── components/
│   │   │   └── SettingsPanel.vue    # 设置面板组件
│   │   ├── router/
│   │   │   └── index.js             # 路由配置
│   │   ├── stores/
│   │   │   └── editor.js            # Pinia 状态管理
│   │   ├── views/
│   │   │   ├── EditorView.vue       # 主编辑器视图
│   │   │   ├── TasksView.vue        # 任务历史视图
│   │   │   └── GalleryView.vue      # 图像库视图
│   │   ├── App.vue                   # 根组件
│   │   └── main.js                   # 应用入口
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
│
├── uploads/                          # 上传文件目录
├── outputs/                          # 输出文件目录
├── logs/                             # 日志目录
├── .gitignore
└── README.md
```

## 环境要求

### 后端环境
- Python 3.9+
- PyTorch 2.0+ (建议使用 CUDA 版本以获得更好的性能)
- CUDA 11.8+ (可选，用于 GPU 加速)
- 至少 8GB 内存 (建议 16GB+)
- NVIDIA 显卡 (可选，用于加速图像生成)

### 前端环境
- Node.js 18+
- npm 或 pnpm 或 yarn

## 安装指南

### 第一步：克隆项目

```bash
git clone <repository-url>
cd An-interactive-image-editing-system-combining-deep-learning-and-language-models
```

### 第二步：配置后端

1. 进入后端目录并创建虚拟环境：

```bash
cd backend

# Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# Windows (CMD)
python -m venv venv
.\venv\Scripts\activate.bat

# Linux/Mac
python -m venv venv
source venv/bin/activate
```

2. 安装 Python 依赖：

```bash
# 基础依赖
pip install -r requirements.txt

# 安装 PyTorch (根据你的 CUDA 版本选择)
# CUDA 11.8:
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118

# CUDA 12.1:
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121

# CPU 版本:
# pip install torch torchvision

# 安装 Diffusers 和 Transformers
pip install diffusers transformers accelerate safetensors

# 安装 RealESRGAN (可选，用于 GAN 超分辨率)
pip install realesrgan basicsr
```

3. 配置环境变量：

```bash
# 复制环境变量示例文件
copy .env.example .env

# 编辑 .env 文件，填入你的 API Key
# Windows: 用记事本或 VS Code 编辑
# Linux/Mac: nano .env 或 vim .env
```

`.env` 文件配置示例：

```env
# OpenAI API Key (用于指令解析，可选但推荐)
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxx

# OpenAI 模型选择
OPENAI_MODEL=gpt-4-turbo-preview

# Hugging Face Token (可选，用于部分模型)
HF_TOKEN=hf_xxxxxxxxxxxxxxxxxxxx

# 计算设备 (cuda 或 cpu)
DEVICE=cuda

# 其他配置保持默认即可
```

### 第三步：配置前端

1. 进入前端目录并安装依赖：

```bash
cd ../frontend

# 使用 npm
npm install

# 或使用 pnpm (推荐)
pnpm install

# 或使用 yarn
yarn install
```

## 运行方式

### 方式一：分别启动后端和前端

1. **启动后端服务**：

```bash
cd backend
.\venv\Scripts\Activate.ps1  # 激活虚拟环境
python main.py
```

后端服务将在 `http://localhost:8000` 启动。

你可以访问以下地址：
- API 文档: `http://localhost:8000/docs`
- 健康检查: `http://localhost:8000/api/v1/health`

2. **启动前端开发服务器**：

打开一个新的终端窗口：

```bash
cd frontend

# npm
npm run dev

# pnpm
pnpm dev

# yarn
yarn dev
```

前端将在 `http://localhost:3000` 启动。

### 方式二：使用启动脚本 (Windows)

创建一个 `start.bat` 文件：

```batch
@echo off
echo Starting Image Editing System...

echo Starting Backend...
start cmd /k "cd backend && .\venv\Scripts\activate.bat && python main.py"

echo Waiting for backend to start...
timeout /t 5 /nobreak >nul

echo Starting Frontend...
start cmd /k "cd frontend && npm run dev"

echo Both services are starting!
echo Backend: http://localhost:8000
echo Frontend: http://localhost:3000
pause
```

## 使用指南

### 1. 访问系统

打开浏览器访问 `http://localhost:3000`

### 2. 上传图片

- 点击"选择图片"按钮
- 选择你想要编辑的图片 (支持 JPG、PNG、WebP、BMP 格式)

### 3. 输入编辑指令

在"编辑指令"文本框中用日常语言描述你的需求，例如：

```
把背景换成海边，让天空更蓝一些，整体风格改成油画风
```

```
给这张照片增加亮度和对比度，把人物的衣服换成红色
```

```
把图片放大2倍，去掉噪点，让画面更清晰
```

```
删除画面中的垃圾桶，换成一束鲜花
```

### 4. 快速模板

你也可以点击"快速模板"区域的标签，快速选择常用的编辑风格。

### 5. 高级参数设置 (可选)

展开"高级参数"可以调整：
- **随机种子**：固定种子可获得可复现的结果
- **编辑强度**：控制图像变化的程度 (0-1，默认 0.75)
- **引导强度**：控制提示词对生成的影响 (1-20，默认 7.5)

### 6. 开始编辑

点击"开始编辑"按钮，系统将：
1. 解析你的指令，拆分为具体操作
2. 显示解析结果供你确认
3. 自动执行所有编辑操作
4. 实时显示处理进度

### 7. 查看结果

编辑完成后，你可以：
- 对比原图和编辑后的效果
- 撤销/重做操作
- 下载最终结果
- 查看任务历史

## API 接口文档

启动后端后，访问 `http://localhost:8000/docs` 查看完整的 Swagger API 文档。

### 主要接口

| 接口 | 方法 | 描述 |
|------|------|------|
| `/api/v1/images/upload` | POST | 上传图片 |
| `/api/v1/images/{image_id}` | GET | 获取图片 |
| `/api/v1/edit/parse` | POST | 解析编辑指令 |
| `/api/v1/edit/submit` | POST | 提交编辑任务 |
| `/api/v1/tasks/{task_id}` | GET | 查询任务状态 |
| `/api/v1/tasks/{task_id}/result` | GET | 获取任务结果 |
| `/api/v1/tasks` | GET | 列出所有任务 |

## 常见问题

### Q1: 没有 GPU 可以运行吗？

可以。系统支持 CPU 模式，但图像生成速度会较慢。在 `.env` 文件中设置：

```env
DEVICE=cpu
```

对于 CPU 模式，建议使用较小的图片尺寸。

### Q2: 没有 OpenAI API Key 可以用吗？

可以。系统内置了规则解析引擎，可以处理常见的编辑指令。但效果可能不如使用 GPT-4 精确。

建议获取 OpenAI API Key 以获得最佳体验。

### Q3: 模型下载需要多长时间？

首次运行时，系统会自动从 Hugging Face 下载所需的模型：
- Stable Diffusion XL: 约 6GB
- RealESRGAN: 约 64MB

下载时间取决于你的网络速度，请耐心等待。模型只会下载一次。

### Q4: 支持哪些图像格式？

上传支持：JPG、PNG、WebP、BMP
输出默认：PNG (保持透明通道)

### Q5: 如何提升生成质量？

1. 使用更详细的指令描述
2. 调整编辑强度 (strength)
3. 使用高分辨率的输入图片
4. 配置 GPU 加速以支持更大的模型

## 故障排除

### 问题: CUDA 内存不足

解决方案：
1. 减小输入图片尺寸
2. 使用 CPU 模式 (`DEVICE=cpu`)
3. 关闭其他占用 GPU 的程序

### 问题: 模型下载失败

解决方案：
1. 检查网络连接
2. 配置 Hugging Face 镜像：
```bash
# 设置 Hugging Face 镜像
set HF_ENDPOINT=https://hf-mirror.com
```

### 问题: 前端无法连接后端

解决方案：
1. 确认后端服务已启动 (端口 8000)
2. 检查 `vite.config.js` 中的代理配置
3. 确认没有防火墙阻止端口

## 技术栈

### 后端
- **Web 框架**: FastAPI
- **深度学习**: PyTorch
- **图像生成**: Diffusers (Stable Diffusion)
- **超分辨率**: RealESRGAN
- **图像处理**: Pillow, OpenCV
- **大语言模型**: OpenAI API
- **日志**: Loguru

### 前端
- **框架**: Vue 3
- **构建工具**: Vite
- **状态管理**: Pinia
- **路由**: Vue Router
- **UI 组件**: Element Plus
- **HTTP 客户端**: Axios
- **样式**: SCSS

## 许可证

本项目仅供学习和研究使用。

## 贡献

欢迎提交 Issue 和 Pull Request！

## 联系方式

如有问题或建议，请通过以下方式联系：
- 提交 GitHub Issue
- 发送邮件至开发者邮箱

---

**注意**: 本项目需要较大的计算资源。建议在配备 NVIDIA 显卡和足够内存的计算机上运行以获得最佳体验。
