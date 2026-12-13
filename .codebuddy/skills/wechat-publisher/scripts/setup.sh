#!/usr/bin/env bash
# setup.sh - 从项目根 .env 读取微信公众号环境变量
# Usage: source ./setup.sh

ENV_FILE="$(git rev-parse --show-toplevel)/.env"

# 检查 .env 是否存在
if [ ! -f "$ENV_FILE" ]; then
    echo "❌ 找不到 .env 文件: $ENV_FILE"
    echo ""
    echo "请在项目根 .env 中添加微信公众号凭证："
    echo ""
    echo "## 🔐 WeChat Official Account (微信公众号)"
    echo ""
    echo "WECHAT_APP_ID=your_app_id"
    echo "WECHAT_APP_SECRET=your_app_secret"
    exit 1
fi

# 从 .env 提取凭证
WECHAT_APP_ID=$(grep -E "^(export )?WECHAT_APP_ID=" "$ENV_FILE" | head -1 | sed -E 's/^(export )?WECHAT_APP_ID=//' | sed 's/\r$//' | tr -d ' "')
WECHAT_APP_SECRET=$(grep -E "^(export )?WECHAT_APP_SECRET=" "$ENV_FILE" | head -1 | sed -E 's/^(export )?WECHAT_APP_SECRET=//' | sed 's/\r$//' | tr -d ' "')

# 检查是否成功提取
if [ -z "$WECHAT_APP_ID" ] || [ -z "$WECHAT_APP_SECRET" ]; then
    echo "❌ 无法从 .env 读取凭证！"
    echo ""
    echo "请确保 .env 包含以下格式："
    echo ""
    echo "WECHAT_APP_ID=your_app_id"
    echo "WECHAT_APP_SECRET=your_app_secret"
    exit 1
fi

# 设置环境变量
export WECHAT_APP_ID
export WECHAT_APP_SECRET

echo "✅ 微信公众号环境变量已从 .env 加载！"
echo ""
echo "  WECHAT_APP_ID=${WECHAT_APP_ID:0:10}..."
echo "  WECHAT_APP_SECRET=****** (已隐藏)"
echo ""
echo "💡 提示：这些变量仅在当前 shell 会话有效"
