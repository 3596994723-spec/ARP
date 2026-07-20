# Issue-001: 首页加载时 getThemeColors 函数报错

## 基本信息
- 严重程度：P2 - 中等
- 页面：首页/上传页
- 设备：桌面端
- 浏览器：Chrome

## 问题描述
首页加载时，控制台出现 JS 错误：`[getThemeColors] TypeError: Cannot destructure property 'exportedColors' of 'undefined' as it is undefined.`

## 复现步骤
1. 访问 http://localhost:5174/home
2. 打开浏览器控制台
3. 观察到错误信息

## 预期行为
页面加载时不应有任何 JavaScript 错误。

## 实际行为
页面加载后控制台出现一个 TypeError 错误，与 getThemeColors 函数相关。错误信息显示尝试从 undefined 对象中解构 exportedColors 属性。

## 截图证据
- 截图：screenshots/desktop/01-home/home-baseline.png
- 控制台错误：
```
[error] [getThemeColors] TypeError: Cannot destructure property 'exportedColors' of 'undefined' as it is undefined.
at :433:12185
```

## 影响范围
该错误出现在页面加载阶段，虽然当前页面视觉上可以正常显示，但可能影响主题相关功能或导致某些依赖主题颜色的组件渲染异常。需要进一步调查 getThemeColors 函数的调用上下文。
