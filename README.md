# AstrBot Link Sanitizer

🔗 AstrBot 链接清理与解析插件 - 自动清理追踪参数、解析短链接和知乎内容

## ✨ 功能特性

- 🧹 **自动清理追踪参数** - 移除 UTM、分享参数等追踪参数
- 🔓 **短链接解析** - 支持解析 b23.tv、t.cn、xhslink.com 等短链接
- 📝 **知乎内容解析** - 自动解析知乎问答、专栏文章，显示标题和摘要
- 🗃️ **知乎内容补档** - 自动附加 archive.ph 补档链接，内容被删除后仍可查看
- 📱 **JSON卡片支持** - 从 QQ 卡片等 JSON 消息中提取链接

## 📋 支持的平台

### 链接清理
- ✅ B站
- ✅ 小红书
- ✅ 知乎
- ✅ 微信公众号
- ✅ 淘宝/京东
- ✅ 通用网站

### 短链接解析
- ✅ b23.tv (B站)
- ✅ t.cn / url.cn (新浪/QQ)
- ✅ xhslink.com (小红书)
- ✅ 163cn.tv (网易云音乐)
- ✅ tb.cn / 3.cn (淘宝/京东)
- ✅ bit.ly / tinyurl.com 等通用短链接

### 内容解析
- ✅ 知乎问答
- ✅ 知乎回答
- ✅ 知乎专栏文章
- ✅ 知乎内容补档（archive.ph）

## 🚀 安装

1. 将插件文件夹放入 AstrBot 的 `addons/plugins/` 目录
2. 重启 AstrBot 或在管理面板中加载插件
3. 在管理面板中配置插件选项

## ⚙️ 配置项

### 基础设置

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `enable_auto_clean` | 启用自动链接清理 | ✅ 开启 |
| `enable_shortlink_resolve` | 启用短链接解析 | ✅ 开启 |
| `enable_zhihu_parse` | 启用知乎解析 | ✅ 开启 |
| `enable_json_card_parse` | 启用 JSON 卡片解析 | ✅ 开启 |
| `enable_zhihu_archive` | 启用知乎内容补档 | ❌ 关闭 |

### 回复设置

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `reply_mode` | 回复模式（单独发送/合并发送/静默） | 合并发送 |
| `include_original_link` | 包含原始链接 | ❌ 关闭 |
| `max_preview_length` | 知乎预览最大长度 | 500 |

### 高级设置

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `custom_tracking_params` | 自定义追踪参数（逗号分隔） | 空 |

## 📖 使用方法

直接在群内发送包含链接的消息即可自动处理：

1. **自动清理** - 发送带有追踪参数的链接，自动返回清理后的链接
2. **短链接解析** - 发送短链接，自动解析并返回原始链接
3. **知乎解析** - 发送知乎链接，自动显示标题、作者和摘要
4. **知乎补档** - 开启 `enable_zhihu_archive` 后，自动附加 archive.ph 补档链接

示例：
```
用户: https://www.bilibili.com/video/BV1xx411c7mD?spm_id_from=333.788
Bot: 清理后: https://www.bilibili.com/video/BV1xx411c7mD
      移除参数: spm_id_from
```

## 📁 项目结构

```
astrbot_link_sanitizer/
├── main.py                 # 主插件入口
├── metadata.yaml           # 插件元信息
├── _conf_schema.json       # 配置项定义
├── requirements.txt        # 依赖
├── README.md              # 说明文档
└── core/
    ├── __init__.py
    ├── cleaners/          # 链接清理模块
    │   ├── __init__.py
    │   ├── base_cleaner.py
    │   ├── bilibili_cleaner.py
    │   ├── xiaohongshu_cleaner.py
    │   └── zhihu_cleaner.py
    ├── resolvers/         # 链接解析模块
    │   ├── __init__.py
    │   ├── shortlink_resolver.py
    │   └── zhihu_resolver.py
    └── common/            # 公共工具
        ├── __init__.py
        ├── exceptions.py
        ├── paths.py
        └── utils.py
```

## 🔧 依赖

- httpx>=0.27.0
- beautifulsoup4>=4.12.0

## 📝 更新日志

### v1.0.3
- ✨ 新增知乎内容补档功能（archive.ph）

### v1.0.0
- ✨ 初始版本发布
- ✅ 支持链接追踪参数清理
- ✅ 支持短链接解析
- ✅ 支持知乎内容解析
- ✅ 支持 JSON 卡片链接提取

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

本项目采用 MIT 许可证。

## 🙏 致谢

- [short-link-tracker-remover](https://github.com/Yuiinars/short-link-tracker-remover) - 链接清理参考
- [astrbot_plugin_link_resolver](https://github.com/vacacia/astrbot_plugin_link_resolver) - AstrBot 插件参考