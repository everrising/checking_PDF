# AI论文格式检查器

一个基于Python和大模型的智能论文格式审查工具，帮助作者检查AI论文是否符合目标期刊/会议的格式要求。

## 功能特性

- 📄 **PDF智能分析**: 自动提取PDF文本、字体、布局、图像和表格信息
- 🌐 **自动爬取格式要求**: 从期刊官网自动获取最新的投稿格式要求
- 🤖 **大模型智能审查**: 支持国产大模型（阿里云通义千问）和OpenAI GPT系列
- 🎨 **友好的Web界面**: 提供直观的上传界面和详细的分析结果展示
- 🔍 **详细的问题定位**: 按严重程度分类展示格式问题，附带修改建议

## 项目结构

```
checking_PDF/
├── app.py                 # Flask Web应用主入口
├── config.py              # 配置文件
├── requirements.txt       # Python依赖
├── pdf_processor.py       # PDF处理模块
├── web_scraper.py         # 网页爬取模块
├── llm_integration.py     # 大模型集成模块
├── .env.example           # 环境变量示例
├── templates/
│   ├── index.html         # 上传页面
│   └── results.html       # 结果页面
└── uploads/               # 上传文件临时目录
```

## 安装步骤

### 1. 克隆项目

```bash
cd checking_PDF
```

### 2. 创建虚拟环境

```bash
python -m venv venv
```

激活虚拟环境：
- Windows: `venv\Scripts\activate`
- Linux/Mac: `source venv/bin/activate`

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置环境变量

复制 `.env.example` 为 `.env` 并配置相应的API密钥：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
SECRET_KEY=your_secret_key_here

# OpenAI配置（可选）
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4

# 阿里云通义千问配置（推荐，国产大模型）
DASHSCOPE_API_KEY=your_dashscope_api_key_here
DASHSCOPE_MODEL=qwen-plus

# 默认使用的大模型提供商
DEFAULT_LLM_PROVIDER=dashscope
```

## API密钥获取

### 阿里云通义千问（推荐）

1. 访问 [阿里云百炼平台](https://bailian.console.aliyun.com/)
2. 注册/登录阿里云账号
3. 开通模型服务并获取API密钥
4. 支持的模型：
   - `qwen-turbo`: 通义千问极速版
   - `qwen-plus`: 通义千问增强版（推荐）
   - `qwen-max`: 通义千问最大版

### OpenAI

1. 访问 [OpenAI官网](https://platform.openai.com/)
2. 注册/登录账号
3. 进入API Keys页面获取密钥

## 使用方法

### 启动Web服务

```bash
python app.py
```

服务将在 `http://localhost:5000` 启动。

### 使用界面

1. **上传PDF文件**: 点击或拖拽PDF文件到上传区域
2. **选择目标期刊**: 从下拉菜单选择目标会议/期刊
   - 支持的预配置期刊：CVPR, ICCV, NeurIPS, ICLR, AAAI
   - 或者输入自定义格式要求URL
3. **选择大模型**: 选择使用哪个大模型进行分析
4. **开始分析**: 点击"开始分析"按钮
5. **查看结果**: 分析完成后会显示详细的格式检查报告

### API接口

也可以通过API接口使用：

```bash
curl -X POST http://localhost:5000/api/analyze \
  -F "pdf_file=@/path/to/paper.pdf" \
  -F "journal=cvpr" \
  -F "llm_provider=dashscope"
```

## 模块说明

### PDFProcessor (`pdf_processor.py`)

负责处理PDF文件，提取以下信息：
- 文本内容（按页分隔）
- 字体信息（字体名称、字号、出现次数）
- 页面布局（页面尺寸、行位置）
- 图像信息（位置、尺寸）
- 表格数据

### WebScraper (`web_scraper.py`)

负责从期刊官网爬取格式要求：
- 自动爬取主页面和相关链接
- 提取标题、段落、列表、表格
- 智能识别格式要求相关内容
- 支持深度2层的链接爬取

### LLM Integration (`llm_integration.py`)

大模型集成模块，支持多个提供商：

**BaseLLMProvider**: 抽象基类，定义统一接口

**OpenAIProvider**: OpenAI GPT系列模型
- 支持 `gpt-4`, `gpt-3.5-turbo` 等

**DashScopeProvider**: 阿里云通义千问（国产大模型）
- 支持 `qwen-turbo`, `qwen-plus`, `qwen-max`

**分析功能**:
- 系统提示词设计为专业的格式审查专家
- 输出结构化JSON格式
- 包含问题分类、严重程度、位置、修改建议

## 配置说明

### 添加新期刊

在 `config.py` 的 `JOURNALS` 字典中添加：

```python
JOURNALS = {
    # ... 现有配置
    'your_journal': {
        'name': '期刊全称',
        'format_url': '格式要求页面URL'
    }
}
```

### 调整爬取深度

在 `app.py` 的 `process_paper` 函数中修改：

```python
format_data = scraper.scrape_journal_format_requirements(format_url, max_depth=2)
```

## 注意事项

1. **API费用**: 使用大模型API会产生费用，请确保账户有足够余额
2. **爬取限制**: 网页爬取有延迟限制，避免对目标网站造成压力
3. **结果仅供参考**: 分析结果由AI生成，建议以期刊官方要求为准
4. **PDF质量**: 对于扫描版PDF，文本提取可能不准确
5. **隐私保护**: 上传的PDF文件会在分析后自动删除

## 常见问题

**Q: 为什么爬取格式要求失败？**
- 检查网络连接
- 确认URL是否正确
- 部分网站可能有反爬机制

**Q: 大模型调用失败？**
- 检查API密钥是否正确
- 确认账户有足够额度
- 检查网络是否能访问API服务

**Q: 分析结果不准确？**
- 尝试使用更高级的模型（如 qwen-max 或 gpt-4）
- 确认爬取的格式要求内容完整
- 可以尝试手动提供格式要求URL

## 开发计划

- [ ] 支持更多国产大模型（文心一言、星火等）
- [ ] 添加格式要求缓存机制
- [ ] 支持批量处理多个PDF
- [ ] 添加导出报告功能（PDF/Word）
- [ ] 支持自定义格式检查规则
- [ ] 添加模板下载功能

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request！
