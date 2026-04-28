# 基金净值采集与分析系统 — 需求文档

> 版本：v1.0  
> 日期：2026-04-27

---

## 一、项目概述

### 1.1 项目背景
为个人投资者提供一套自动化基金净值采集、可视化分析、策略回测及交易信号提示的一站式系统，帮助用户科学决策、降低人工操作成本。

### 1.2 项目目标
- 自动、稳定、准确地采集基金净值数据
- 提供直观的 K 线图及技术指标查看
- 支持用户自定义策略进行历史回测
- 基于策略实时生成买卖信号提示
- 自动采集并管理持仓数据

### 1.3 目标用户
- 个人基金投资者
- 量化策略研究者
- 理财顾问

---

## 二、系统架构概览

```
┌──────────────────────────────────────────────────────────────┐
│                        前端展示层 (Vite + Vue3)               │
│   K线图表 │ 策略回测面板 │ 买卖信号 │ 持仓管理 │ 系统配置      │
└───────────────────────────┬──────────────────────────────────┘
                            │ REST API / WebSocket
┌───────────────────────────┴──────────────────────────────────┐
│                     后端服务层 (FastAPI + PM2)                 │
│  数据采集服务 │ 策略引擎(TA-Lib) │ 信号服务 │ 持仓服务 │ 用户服务│
└───────────────────────────┬──────────────────────────────────┘
                            │
┌───────────────────────────┴──────────────────────────────────┐
│                        数据存储层                              │
│  时序数据库(净值) │ 关系数据库(持仓/用户) │ 缓存(Redis)         │
└──────────────────────────────────────────────────────────────┘

部署方式：Vite build → Nginx 静态托管 | FastAPI → PM2 进程管理
```

---

## 三、功能需求详细说明

### 3.1 模块一：基金净值定时采集

#### 3.1.1 数据源管理
| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| DC-001 | 多数据源支持 | 支持天天基金、蛋卷基金、东方财富、新浪财经等数据源 | P0 |
| DC-002 | 数据源配置 | 可配置数据源优先级、请求频率、超时时间、重试策略 | P0 |
| DC-003 | 数据源健康检查 | 定时检测数据源可用性，自动切换备用源 | P1 |
| DC-004 | 数据源鉴权 | 支持需要 API Key 的数据源配置 | P2 |

#### 3.1.2 采集任务调度
| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| DC-005 | 定时采集 | 支持 Cron 表达式配置采集周期，默认每个交易日 15:30-20:00 间采集 | P0 |
| DC-006 | 事件驱动采集 | 收到净值更新通知后立即采集 | P1 |
| DC-007 | 手动触发采集 | 用户可手动触发单只/批量基金净值采集 | P0 |
| DC-008 | 历史数据补采 | 支持指定日期范围批量补采历史净值 | P0 |
| DC-009 | 增量采集 | 仅采集新增/变更数据，避免重复写入 | P0 |

#### 3.1.3 基金池管理
| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| DC-010 | 基金池维护 | 用户可添加/删除/分组关注的基金 | P0 |
| DC-011 | 基金信息同步 | 自动同步基金名称、类型、基金经理、规模、费率等基础信息 | P1 |
| DC-012 | 基金分类 | 按类型（股票型/混合型/债券型/指数型/QDII/FOF等）自动分类 | P1 |
| DC-013 | 基金搜索 | 支持按代码、名称、拼音首字母搜索基金 | P0 |

#### 3.1.4 数据质量保障
| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| DC-014 | 数据校验 | 采集后校验：净值非负、涨跌幅在合理区间(-10%~10%，特殊除外)、日期合法 | P0 |
| DC-015 | 异常告警 | 净值异常（暴涨暴跌/停更/数据缺失）时推送告警 | P0 |
| DC-016 | 数据去重 | 同一基金同一日期的净值只保留最新一条有效记录 | P0 |
| DC-017 | 数据修复 | 支持手动修正错误数据并记录修改日志 | P1 |
| DC-018 | QDII延迟处理 | QDII基金净值T+2公布，采集调度需延迟两天，并在界面标注"估值/待确认"状态 | P1 |
| DC-019 | 基金状态监控 | 监控基金暂停申购/恢复/限购/清盘等状态变更，及时更新 fund_info | P1 |

---

### 3.2 模块二：净值查看（K线及常见指标）

#### 3.2.1 K线图表

> **基金K线特殊说明**：基金净值不同于股票，仅有每日单位净值（收盘价）和累计净值，无盘中开/高/低/成交量数据。因此：
> - **日K线**：以当日净值为收盘价，开盘价=前日净值，最高/最低价取开盘与收盘的较大/较小值（单点数据退化为十字星或阳/阴线）
> - **周/月K线**：周首净值作为开盘价，周末净值作为收盘价，期间最高/最低净值作为高低价
> - 如有基金盘中估值数据（如天天基金实时估值），可构建更丰富的日内K线（P2扩展）

| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| KV-001 | 日K线 | 展示日频净值K线，收盘=当日净值，开盘=前日净值，高/低取二者极值 | P0 |
| KV-002 | 周K线 / 月K线 | 支持周频、月频K线切换，取期间首/末/最高/最低净值 | P0 |
| KV-003 | 年K线 / 季K线 | 支持年频、季频K线切换 | P2 |
| KV-004 | 自定义周期 | 用户可自定义K线周期（如3日、5日等） | P2 |
| KV-005 | 时间范围选择 | 支持 1月/3月/6月/1年/3年/5年/全部 时间范围快速切换 | P0 |
| KV-006 | 自定义时间区间 | 用户手动选择起止日期 | P0 |
| KV-007 | K线缩放与拖拽 | 支持鼠标滚轮缩放、拖拽平移 | P0 |
| KV-008 | 十字光标 | 鼠标悬停显示十字光标及对应日期/净值信息 | P0 |
| KV-009 | 净值走势线模式 | 除K线外，提供纯折线走势图模式（更适合基金净值展示） | P0 |

#### 3.2.2 技术指标

> **实现说明**：所有技术指标均基于 **TA-Lib** 库计算，TA-Lib 提供 150+ 种金融技术指标的 C 层高性能实现，通过 `ta-lib-python` 封装在 Python 端调用，单次百万级数据点计算耗时在毫秒级。

| 编号 | 需求项 | 说明 | TA-Lib 函数 | 优先级 |
|------|--------|------|-------------|--------|
| KV-010 | MA（移动平均线） | 支持 MA5/MA10/MA20/MA60/MA120/MA250，可自定义周期 | `talib.MA(type=SMA/EMA)` | P0 |
| KV-011 | EMA（指数移动平均线） | 支持自定义周期 | `talib.EMA()` | P1 |
| KV-012 | MACD | DIF、DEA、MACD柱状图，可自定义快/慢/信号周期 | `talib.MACD(fastperiod=12, slowperiod=26, signalperiod=9)` | P0 |
| KV-013 | KDJ | K、D、J 三线，可自定义周期 | `talib.STOCH()` + (2*K-D) 计算 J 值 | P0 |
| KV-014 | RSI | 支持多周期 RSI（6/12/24），可自定义 | `talib.RSI(timeperiod=14)` | P1 |
| KV-015 | BOLL（布林带） | 上轨/中轨/下轨，可自定义周期与标准差倍数 | `talib.BBANDS(timeperiod=20, nbdevup=2, nbdevdn=2)` | P1 |
| KV-016 | ATR（真实波幅） | 衡量基金净值波动幅度，辅助止损位设置 | `talib.ATR(timeperiod=14)` | P1 |
| KV-017 | 成交量 | 基金无直接成交量，可展示「份额变动」或「资金流入流出」（如数据源提供） | — | P2 |
| KV-018 | 指标叠加 | 支持多指标同时显示，主图/副图自由组合 | 多函数组合调用 | P1 |
| KV-019 | 指标参数自定义 | 所有指标参数均可在界面上实时调整并刷新 | 参数透传至 TA-Lib 函数 | P1 |

#### 3.2.3 净值数据展示
| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| KV-020 | 净值列表 | 表格形式展示历史净值（日期/单位净值/累计净值/日涨跌幅） | P0 |
| KV-021 | 净值排序 | 支持按日期、净值、涨跌幅排序 | P0 |
| KV-022 | 净值导出 | 支持 CSV/Excel 格式导出净值数据 | P1 |
| KV-023 | 基金对比 | 支持多只基金K线叠加对比（归一化） | P1 |
| KV-024 | 基金详情页 | 展示基金基础信息、净值走势、阶段涨幅、同类排名 | P0 |
| KV-025 | 暗黑模式 | 支持亮色/暗色主题切换，K线图表自适应 | P1 |
| KV-026 | 移动端适配 | K线图、净值列表等核心页面响应式适配 | P1 |

---

### 3.3 模块三：策略回测

#### 3.3.1 策略定义
| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| BT-001 | 内置策略模板 | 提供常用策略模板：定投策略、均线策略、动量策略、估值策略 | P0 |
| BT-002 | 自定义策略 | 用户可编写策略代码（Python DSL / 可视化条件组合） | P0 |
| BT-003 | 策略参数 | 策略参数可配置化，回测时可在界面调整 | P0 |
| BT-004 | 策略导入/导出 | 支持策略脚本文件的导入与导出 | P1 |
| BT-005 | 策略版本管理 | 策略修改后保留历史版本，可回滚 | P2 |

#### 3.3.2 回测引擎

> **基金回测特殊约束**：
> - 基金以收盘净值成交，不存在盘中交易；信号触发日T，实际成交日为T+1（以T+1净值确认）
> - QDII基金成交延迟为T+2
> - 基金存在大额限购（单日申购上限）、暂停申购/赎回等状态，回测需模拟此类约束
> - 赎回费率随持有时间阶梯递减，回测需按实际持有天数计算

| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| BT-006 | 回测时间范围 | 用户指定回测起止日期 | P0 |
| BT-007 | 初始资金设置 | 可设置回测初始资金、定投金额 | P0 |
| BT-008 | 交易费用模型 | 申购费率（打折可选）、赎回费率（按持有时间阶梯）、管理费/托管费，默认使用基金实际费率 | P0 |
| BT-009 | 买入/卖出信号 | 策略在每个交易日产生 买入/卖出/持有 信号 | P0 |
| BT-010 | T+1成交模拟 | 信号触发后以次日净值成交，QDII以T+2净值成交 | P0 |
| BT-011 | 仓位管理 | 支持固定仓位/动态仓位/全仓等模式 | P1 |
| BT-012 | 分红处理 | 支持分红再投入/分红现金流出两种模式 | P1 |
| BT-013 | 限购/暂停申购模拟 | 回测期间基金限购/暂停时，超出限额的买入指令不予成交 | P1 |
| BT-014 | 最低持有限制 | 模拟基金最低持有份额/金额限制 | P2 |
| BT-015 | 滑点模型 | 支持配置固定滑点/百分比滑点（基金通常滑点极小） | P2 |
| BT-016 | 多基金回测 | 同一策略可应用于多只基金同时回测 | P1 |
| BT-017 | 基准对比 | 回测结果与基准（如沪深300）对比 | P0 |
| BT-018 | 资金空闲利息 | 未投资资金按货币基金收益率计息（可配置） | P2 |

#### 3.3.3 回测结果展示
| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| BT-015 | 收益曲线 | 策略净值曲线 vs 基准净值曲线 | P0 |
| BT-016 | 回撤曲线 | 最大回撤曲线，标注最大回撤区间 | P0 |
| BT-017 | 交易记录列表 | 每笔交易的时间、方向、价格、数量、手续费 | P0 |
| BT-018 | 关键指标 | 年化收益率、累计收益率、最大回撤率、夏普比率、卡尔玛比率、胜率、盈亏比、交易次数 | P0 |
| BT-019 | 月度收益热力图 | 按月展示收益分布 | P1 |
| BT-020 | 年度收益统计 | 按年汇总收益 | P1 |
| BT-021 | 回测报告导出 | 支持 PDF/HTML 格式导出回测报告 | P2 |
| BT-022 | 回测结果保存 | 回测结果可保存至历史记录，方便后续查看对比 | P1 |

---

### 3.4 模块四：买卖点提示

#### 3.4.1 信号生成

> **实现说明**：技术指标信号基于 **TA-Lib** 实时计算结果判定，通过比对前后两根K线的指标值判断交叉/突破事件。

| 编号 | 需求项 | 说明 | TA-Lib 函数 | 优先级 |
|------|--------|------|-------------|--------|
| SP-001 | 技术指标信号 | 基于技术指标交叉/突破等条件生成信号（如 MA 金叉/死叉、MACD 交叉等） | `talib.MA/MACD/STOCH/RSI` 等 | P0 |
| SP-002 | 自定义策略信号 | 用户绑定回测策略到实时数据，策略触发时产生信号 | 自定义策略脚本调用 TA-Lib | P0 |
| SP-003 | 估值信号 | 基于PE/PB百分位生成高估/低估信号 | 外部估值数据 | P1 |
| SP-004 | 定投信号 | 基于定投计划生成定期买入信号 | — | P0 |
| SP-005 | 止盈止损信号 | 达到目标收益率/最大回撤阈值时触发止盈/止损 | `talib.MAXDRAWDOWN` 辅助 | P0 |
| SP-006 | 信号强度 | 信号分为 强/中/弱 三级，提示确定性 | 多指标共振加权判定 | P1 |
| SP-007 | 信号有效期 | 每条信号设置有效期，过期自动失效 | — | P1 |

#### 3.4.2 信号推送
| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| SP-008 | 站内消息 | 系统内消息中心展示信号通知 | P0 |
| SP-009 | 邮件推送 | 信号触发时发送邮件通知 | P1 |
| SP-010 | 微信推送 | 通过 Server酱/企业微信/公众号 推送 | P1 |
| SP-011 | 钉钉/飞书推送 | 支持 Webhook 方式推送到钉钉/飞书群 | P2 |
| SP-012 | 推送规则 | 可配置推送时间、免打扰时段、推送频率限制 | P1 |
| SP-013 | 推送渠道配置 | 用户可启用/禁用各推送渠道 | P0 |

#### 3.4.3 信号管理
| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| SP-014 | 信号列表 | 按时间倒序展示所有信号，支持按基金/类型/方向筛选 | P0 |
| SP-015 | 信号标记 | 用户可对信号标记为 已执行/已忽略/待观察 | P0 |
| SP-016 | 信号回溯 | 查看历史信号的触发原因及后续走势 | P1 |
| SP-017 | 信号准确率统计 | 统计策略信号的历史准确率 | P1 |
| SP-018 | K线信号标注 | 在K线图上标注买卖信号点位 | P0 |

---

### 3.5 模块五：持仓数据采集

#### 3.5.1 持仓数据导入
| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| HD-001 | 手动录入 | 用户手动录入持仓基金代码、份额、成本价、买入日期 | P0 |
| HD-002 | CSV批量导入 | 支持 CSV/Excel 模板批量导入持仓数据 | P0 |
| HD-003 | 券商数据对接 | 对接主流券商（天天基金/蛋卷/支付宝等）导出的持仓数据 | P1 |
| HD-004 | 基金账单解析 | 解析基金公司发送的定期账单邮件，自动提取持仓 | P2 |
| HD-005 | 交易记录导入 | 导入历史交易流水（申购/赎回/分红），自动计算持仓 | P0 |

#### 3.5.2 持仓管理
| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| HD-006 | 持仓列表 | 展示当前所有持仓基金及关键数据 | P0 |
| HD-007 | 实时估值 | 基于最新净值计算持仓市值、浮动盈亏 | P0 |
| HD-008 | 持仓占比 | 饼图展示各基金/类型持仓占比 | P0 |
| HD-009 | 成本计算 | 支持加权平均成本/先进先出/后进先出等成本计算方法 | P1 |
| HD-010 | 份额变动记录 | 记录每次申购/赎回/分红导致的份额变动 | P0 |
| HD-011 | 持仓同步 | 多设备间持仓数据同步 | P2 |

#### 3.5.3 持仓分析
| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| HD-012 | 收益分析 | 持仓总收益/分基金收益/分阶段收益 | P0 |
| HD-013 | 收益走势图 | 持仓总市值走势曲线 | P0 |
| HD-014 | 收益率计算 | 持仓收益率、年化收益率、超额收益 | P0 |
| HD-015 | 风险分析 | 持仓波动率、最大回撤、风险敞口 | P1 |
| HD-016 | 资产配置分析 | 按基金类型/行业/市场分布分析配置情况 | P1 |
| HD-017 | 再平衡建议 | 偏离目标配置时提供再平衡建议 | P2 |
| HD-018 | 税务计算 | 估算赎回税费 | P2 |

---

### 3.6 模块六：系统管理

#### 3.6.1 用户管理
| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| SM-001 | 用户注册/登录 | 邮箱/手机号注册，支持第三方登录 | P0 |
| SM-002 | 数据隔离 | 用户间数据完全隔离 | P0 |
| SM-003 | 数据备份 | 支持用户数据备份与恢复 | P1 |

#### 3.6.2 系统配置
| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| SM-004 | 采集参数配置 | 采集时间、频率、超时、重试等参数可配 | P0 |
| SM-005 | 交易日历 | 维护中国A股交易日历，非交易日不采集 | P0 |
| SM-006 | 系统日志 | 记录所有采集/计算/推送操作日志 | P1 |
| SM-007 | 任务监控 | 采集任务执行状态监控面板 | P1 |

---

### 3.7 模块七：界面设计规范

#### 3.7.1 全局布局与导航

| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| UI-001 | 侧边栏导航 | 左侧固定侧边栏，包含：仪表盘、基金池、K线分析、策略回测、信号中心、持仓管理、系统设置 | P0 |
| UI-002 | 侧边栏折叠 | 侧边栏支持展开（220px）/ 折叠（64px 图标模式）切换，用户偏好持久化 | P1 |
| UI-003 | 顶部工具栏 | 右上角固定：全局基金搜索框、消息通知铃铛（未读数角标）、主题切换、用户头像下拉菜单 | P0 |
| UI-004 | 面包屑导航 | 页面顶部显示当前位置面包屑，支持快速回退 | P1 |
| UI-005 | 多标签页 | 支持已访问页面以标签页形式保留，可关闭/切换，最多保留10个标签 | P2 |
| UI-006 | 页面最大宽度 | 内容区最大宽度 1440px，超宽屏幕居中显示，避免阅读疲劳 | P1 |

#### 3.7.2 设计系统 — 色彩与字体

| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| UI-007 | 主题色 | 主色调 `#1677FF`（蓝），用于主要按钮、选中态、链接；辅助色 `#52C41A`（涨/绿）、`#F5222D`（跌/红） | P0 |
| UI-008 | 涨跌色 | 红涨绿跌（中国市场习惯）：涨 `#F5222D`、跌 `#52C41A`、平 `#8C8C8C`；支持在设置中切换为国际惯例（绿涨红跌） | P0 |
| UI-009 | 暗色主题 | 暗色背景 `#141414`，卡片背景 `#1F1F1F`，文字 `#FFFFFFD9`，边框 `#FFFFFF1A` | P1 |
| UI-010 | 亮色主题 | 亮色背景 `#F5F5F5`，卡片背景 `#FFFFFF`，文字 `#000000D9`，边框 `#0000000F` | P1 |
| UI-011 | 功能色 | 成功 `#52C41A`、警告 `#FAAD14`、错误 `#F5222D`、信息 `#1677FF`，用于提示/徽标/状态标识 | P0 |
| UI-012 | 字体规范 | 标题 20px/600、正文 14px/400、辅助文字 12px/400、数据数字等宽字体 `Tabular Nums`，净值保留4位小数 | P0 |
| UI-013 | 语义化颜色变量 | CSS 变量体系：`--color-rise`、`--color-fall`、`--color-bg`、`--color-card`、`--color-text`、`--color-border`，主题切换时变量整体替换 | P0 |

#### 3.7.3 页面布局设计

**① 仪表盘（Dashboard）**

| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| UI-014 | 仪表盘总览 | 首页仪表盘，四宫格概览卡片：持仓总市值/总收益/今日盈亏/活跃信号数，点击可跳转详情 | P0 |
| UI-015 | 收益走势概览 | 仪表盘中部展示近30天持仓收益走势迷你折线图（sparkline），点击展开详情 | P1 |
| UI-016 | 最新信号摘要 | 仪表盘右侧展示最近5条未处理信号，红/绿标签标注买入/卖出方向 | P0 |
| UI-017 | 关注基金涨跌 | 仪表盘底部展示关注基金当日涨跌排行榜，红绿交替，按涨跌幅排序 | P1 |
| UI-018 | 采集状态指示 | 仪表盘右上角展示最近采集时间与状态（成功✓/失败✗/进行中⟳），点击查看采集日志 | P1 |

**② 基金池页面**

| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| UI-019 | 基金列表视图 | 表格视图：基金代码/名称/类型/最新净值/日涨跌/累计净值/操作（查看/删除），涨跌列红绿着色 | P0 |
| UI-020 | 基金卡片视图 | 可切换为卡片视图：每张卡片展示基金核心信息 + 迷你走势图 | P2 |
| UI-021 | 分组筛选 | 左侧分组树：按类型（股票型/混合型/债券型/指数型…）分组折叠展示，点击筛选 | P0 |
| UI-022 | 添加基金弹窗 | 点击"添加基金"弹出搜索弹窗，支持代码/名称/拼音模糊搜索，结果列表实时更新 | P0 |
| UI-023 | 批量操作 | 勾选多只基金后批量删除/批量采集/批量加入对比 | P1 |

**③ K线分析页面**

| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| UI-024 | K线页三栏布局 | 左侧基金列表（可切换关注池/搜索）、中间K线主区域、右侧基金信息面板 | P0 |
| UI-025 | K线主区域结构 | 从上到下：工具栏（周期/指标/绘图工具）→ 主图区（K线+主图指标）→ 副图区（MACD/KDJ等）→ 净值表格 | P0 |
| UI-026 | 基金信息面板 | 右侧固定面板：基金名称/代码/类型/最新净值/日涨跌/阶段涨幅（近1周/1月/3月/1年）/同类排名/基金经理 | P0 |
| UI-027 | 指标选择器 | 工具栏下拉式指标选择器，主图指标（MA/BOLL）与副图指标（MACD/KDJ/RSI）分区展示，勾选即生效 | P0 |
| UI-028 | 指标参数浮层 | 点击指标旁设置图标弹出参数浮层（如MA周期、MACD快慢线），修改后实时刷新图表 | P1 |
| UI-029 | 买卖信号标注 | K线图上以三角箭头标注买卖信号点位，买入绿色向上▲、卖出红色向下▼，悬停显示信号详情 | P0 |
| UI-030 | K线绘图工具 | 工具栏提供趋势线/水平线/矩形/文本标注等绘图工具，支持拖拽调整和删除 | P2 |
| UI-031 | K线截图分享 | 工具栏"截图"按钮，将当前K线图导出为PNG图片 | P2 |

**④ 策略回测页面**

| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| UI-032 | 回测页面两栏 | 左栏：策略参数配置表单；右栏：回测结果展示（图表+指标卡片） | P0 |
| UI-033 | 策略参数表单 | 分区折叠式表单：基础设置（基金/时间/资金）→ 费用设置 → 仓位设置 → 高级设置（T+1/限购模拟） | P0 |
| UI-034 | 可视化条件构建器 | 针对非编程用户：拖拽式条件组合（如"当MA5上穿MA20 AND RSI<30 → 买入"），生成策略脚本 | P1 |
| UI-035 | 代码编辑器 | 针对编程用户：内嵌 Monaco Editor，支持 Python 语法高亮/自动补全/错误提示 | P1 |
| UI-036 | 回测结果指标卡片 | 顶部4个核心指标卡片：累计收益率、年化收益率、最大回撤率、夏普比率，正收益绿底/负收益红底 | P0 |
| UI-037 | 收益/回撤双轴图 | 图表区上半：策略收益曲线 vs 基准收益曲线（双线叠加）；下半：回撤曲线（面积图，红色填充） | P0 |
| UI-038 | 月度收益热力图 | 按年×月矩阵展示月度收益率，色阶从绿（正收益）到红（负收益），白色为零 | P1 |
| UI-039 | 交易记录表格 | 底部可展开的交易记录表格，每行：日期/方向（买入绿/卖出红标签）/净值/份额/金额/手续费 | P0 |
| UI-040 | 回测进度条 | 点击"开始回测"后，按钮变为进度条，显示"正在计算…(60%)"，完成后自动展示结果 | P1 |

**⑤ 信号中心页面**

| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| UI-041 | 信号卡片列表 | 信号以时间线卡片形式展示，每张卡片：基金名/信号方向(买入/卖出)/信号强度(强●●●/中●●/弱●)/触发时间/触发原因 | P0 |
| UI-042 | 信号方向色标 | 买入信号卡片左侧绿色竖条，卖出信号左侧红色竖条，一眼区分 | P0 |
| UI-043 | 信号筛选栏 | 顶部筛选栏：方向（全部/买入/卖出）、强度（全部/强/中/弱）、状态（全部/待处理/已执行/已忽略）、基金搜索 | P0 |
| UI-044 | 信号操作按钮 | 每张卡片右侧：已执行✓/已忽略✗/查看详情 三个操作按钮 | P0 |
| UI-045 | 信号详情抽屉 | 点击"查看详情"从右侧滑出抽屉面板：信号触发条件描述、触发时指标快照、K线图（标注信号点）、后续走势 | P1 |
| UI-046 | 信号准确率面板 | 页面顶部统计条：近30日信号总数/已执行数/准确率，按策略分组的准确率柱状图 | P1 |

**⑥ 持仓管理页面**

| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| UI-047 | 持仓概览卡片 | 页面顶部3个汇总卡片：总市值/总收益(元)/总收益率(%)，收益正值绿色/负值红色 | P0 |
| UI-048 | 持仓表格 | 主表格：基金代码/名称/持仓份额/成本净值/最新净值/持仓市值/浮动盈亏/盈亏比例/操作，盈亏列红绿着色 | P0 |
| UI-049 | 持仓饼图 | 右侧或顶部：按基金类型的持仓占比环形图，hover 显示具体金额和百分比 | P0 |
| UI-050 | 收益走势图 | 持仓分析区：持仓总市值历史走势折线图，标注买入/卖出操作点 | P0 |
| UI-051 | 添加持仓弹窗 | 弹窗表单：基金搜索/份额/买入净值/买入日期/备注，支持快速选择关注池中的基金 | P0 |
| UI-052 | 导入持仓向导 | 步骤式弹窗：选择导入方式 → 下载模板/上传文件 → 预览数据 → 确认导入，每步有校验和错误提示 | P1 |
| UI-053 | 资产配置雷达图 | 持仓分析区：按风险维度（权益/固收/另类/海外/货币）展示配置雷达图 | P2 |

**⑦ 系统设置页面**

| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| UI-054 | 设置页分组Tab | Tab 分组：个人资料 / 推送设置 / 采集配置 / 主题偏好 / 关于 | P0 |
| UI-055 | 推送渠道开关 | 推送设置中每个渠道（站内/邮件/微信/钉钉）独立开关+配置项，开关使用 Switch 组件 | P0 |
| UI-056 | 免打扰时段 | 推送设置中可配置免打扰时段（如 22:00-08:00），时间选择器 | P1 |
| UI-057 | 主题偏好 | 亮色/暗色/跟随系统三种模式选择，实时预览切换效果 | P1 |
| UI-058 | 涨跌配色切换 | 设置中切换红涨绿跌/绿涨红跌，切换后全局生效 | P1 |

#### 3.7.4 通用交互规范

| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| UI-059 | 加载状态 | 数据加载时展示骨架屏（Skeleton），避免页面空白；长时间操作（回测/补采）显示进度条 | P0 |
| UI-060 | 空状态设计 | 无数据时展示占位插图+引导文案+操作按钮（如"暂无持仓，点击添加"） | P0 |
| UI-061 | 操作确认 | 删除、清仓等不可逆操作弹出二次确认弹窗，需明确按钮文字（"确认删除"而非"确定"） | P0 |
| UI-062 | 操作反馈 | 增删改操作成功后显示全局 Toast 提示（3秒自动消失），失败显示红色错误提示 | P0 |
| UI-063 | 表格分页 | 表格底部统一分页组件：每页条数可选（20/50/100）、总条数展示、页码跳转 | P0 |
| UI-064 | 表格固定列 | 净值/持仓等宽表格，首列（基金代码/名称）和操作列固定，中间列横向滚动 | P1 |
| UI-065 | 数字格式化 | 净值4位小数、涨跌幅2位小数带%、金额千分位逗号分隔、大金额缩写（1.2万/3.5亿） | P0 |
| UI-066 | 日期格式化 | 列表中 `YYYY-MM-DD`，K线十字光标中 `YYYY-MM-DD(周X)`，相对时间（刚刚/5分钟前/今天） | P0 |
| UI-067 | 键盘快捷键 | K线页面支持快捷键：↑↓切换基金、←→平移、+/-缩放、M切换MA、D切换日/周/月 | P2 |
| UI-068 | 返回定位 | 列表页跳转详情后返回，保持之前的滚动位置和筛选条件 | P1 |
| UI-069 | 表单校验 | 表单提交前实时校验，错误字段红色边框+下方错误提示文字，聚焦到第一个错误字段 | P0 |

#### 3.7.5 响应式适配

| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| UI-070 | 断点定义 | 桌面 ≥1200px / 平板 768-1199px / 手机 <768px | P1 |
| UI-071 | 桌面端 | 侧边栏展开+内容区自适应宽度，K线三栏布局 | P0 |
| UI-072 | 平板端 | 侧边栏自动折叠为图标模式，K线页隐藏右侧信息面板（改为弹窗查看），表格列数减少 | P1 |
| UI-073 | 手机端 | 底部Tab导航替代侧边栏，K线全屏展示+底部工具条，表格改为卡片列表，手势缩放K线 | P2 |
| UI-074 | 触控优化 | 移动端K线支持双指缩放、单指拖拽，按钮最小点击区域 44×44px | P2 |

#### 3.7.6 无障碍与国际化

| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| UI-075 | 色盲友好 | 涨跌信号除颜色外增加图标区分（↑涨/↓跌），不依赖纯色传达信息 | P1 |
| UI-076 | ARIA标注 | 图表、表格、弹窗等添加 ARIA 属性，屏幕阅读器可识别 | P2 |
| UI-077 | 国际化预留 | 日期/数字格式支持 locale 配置，文案外置 i18n JSON，预留英文切换能力 | P2 |

#### 3.7.7 动效规范

| 编号 | 需求项 | 说明 | 优先级 |
|------|--------|------|--------|
| UI-078 | 页面切换 | 路由切换使用 fade-slide 过渡（200ms ease-out），避免生硬跳转 | P1 |
| UI-079 | 弹窗/抽屉 | 弹窗 scale+fade 进入（150ms），抽屉 slide-in（200ms），关闭反向动画 | P1 |
| UI-080 | 数据刷新 | 净值/信号数据更新时，数字变化使用 count-up 动画（旧值→新值平滑过渡，300ms） | P2 |
| UI-081 | 列表加载 | 列表项依次淡入（stagger 50ms），骨架屏→真实内容平滑过渡 | P2 |
| UI-082 | 减弱动画 | 尊重系统 `prefers-reduced-motion` 设置，用户开启时关闭非必要动画 | P1 |

---

## 四、非功能需求

### 4.1 性能要求
| 编号 | 需求项 | 指标 |
|------|--------|------|
| NF-001 | 采集延迟 | 交易日净值数据在公布后 30 分钟内采集入库 |
| NF-002 | 页面加载 | K线页面首屏加载时间 ≤ 2秒 |
| NF-003 | 回测性能 | 5年日频数据单基金回测 ≤ 10秒 |
| NF-004 | 并发支持 | 支持 100 用户同时在线使用 |
| NF-005 | 数据容量 | 单用户支持 500 只基金的关注池 |

### 4.2 可靠性要求
| 编号 | 需求项 | 指标 |
|------|--------|------|
| NF-006 | 采集成功率 | 单日采集成功率 ≥ 99.5% |
| NF-007 | 系统可用性 | 系统年可用率 ≥ 99.9% |
| NF-008 | 数据完整性 | 净值数据零丢失 |
| NF-009 | 故障恢复 | 采集服务故障后自动重启，5 分钟内恢复 |

### 4.3 安全要求
| 编号 | 需求项 | 指标 |
|------|--------|------|
| NF-010 | 数据加密 | 用户敏感数据（密码/手机号）加密存储，密码 bcrypt 哈希 |
| NF-011 | 传输安全 | 全站 HTTPS |
| NF-012 | API鉴权 | 所有 API 接口需 JWT Token 鉴权，Token 有效期 2 小时 |
| NF-013 | 数据脱敏 | 日志中敏感信息脱敏 |
| NF-014 | 策略沙箱执行 | 用户自定义策略代码在受限沙箱中执行，禁止文件IO/网络访问/系统调用，超时自动终止 |
| NF-015 | 接口限流 | API 全局限流 100次/分钟/用户，采集类接口 10次/分钟/用户 |
| NF-016 | XSS/CSRF防护 | 前端输入转义，API 设置 CORS 白名单 |
| NF-017 | SQL注入防护 | 使用 ORM 参数化查询，禁止拼接SQL |

### 4.4 可扩展性
| 编号 | 需求项 | 指标 |
|------|--------|------|
| NF-014 | 插件化指标 | 技术指标可插件式扩展 |
| NF-015 | 插件化策略 | 策略引擎支持用户自定义策略插件 |
| NF-016 | 插件化推送 | 推送渠道可插件式扩展 |
| NF-017 | 多市场扩展 | 架构预留港股/美股基金扩展能力 |

---

## 五、技术选型建议

| 层级 | 技术选型 | 说明 |
|------|----------|------|
| 前端框架 | Vue 3 + TypeScript + Vite | Vite 驱动开发与构建，HMR 极速热更新，生产构建开箱即用 |
| 图表库 | ECharts / TradingView Lightweight Charts | 专业K线及指标渲染 |
| UI组件库 | Element Plus / Ant Design Vue | 快速搭建管理界面 |
| 后端框架 | Python FastAPI | 异步高性能 API 服务，原生支持 TA-Lib / pandas 生态，避免跨进程调用开销 |
| 技术指标计算 | TA-Lib (ta-lib-python) | 专业金融技术指标库，覆盖150+指标，C底层高性能计算 |
| 数据处理 | pandas + numpy | 时序数据清洗、计算与转换 |
| 任务调度 | APScheduler / Celery + Redis | 定时采集与异步任务 |
| 关系数据库 | PostgreSQL / MySQL | 用户/持仓/策略/配置数据 |
| 时序数据库 | InfluxDB / TimescaleDB | 净值时序数据存储 |
| 缓存 | Redis | 热点数据缓存、会话管理 |
| 消息队列 | RabbitMQ / Redis Streams | 信号推送异步解耦 |
| 部署 | Vite Build + 静态托管 / PM2 | Vite 构建前端静态资源，后端 PM2 进程管理，轻量部署 |

### 5.1 前端项目结构

```
owl-web/
├── index.html
├── vite.config.ts
├── tsconfig.json
├── package.json
├── public/
└── src/
    ├── main.ts                    # 入口
    ├── App.vue
    ├── router/                    # 路由
    │   └── index.ts
    ├── stores/                    # Pinia 状态管理
    │   ├── fund.ts
    │   ├── portfolio.ts
    │   └── signal.ts
    ├── api/                       # API 请求封装
    │   ├── request.ts             # Axios 实例 + 拦截器
    │   ├── fund.ts
    │   ├── strategy.ts
    │   └── portfolio.ts
    ├── views/                     # 页面
    │   ├── Dashboard.vue          # 首页仪表盘
    │   ├── FundList.vue           # 基金列表
    │   ├── FundDetail.vue         # 基金详情（K线+指标）
    │   ├── Backtest.vue           # 策略回测
    │   ├── SignalList.vue         # 信号中心
    │   ├── Portfolio.vue          # 持仓管理
    │   └── Settings.vue           # 系统配置
    ├── components/                # 组件
    │   ├── kline/                 # K线相关
    │   │   ├── KlineChart.vue     # K线主图
    │   │   ├── IndicatorPanel.vue # 指标副图
    │   │   └── KlineToolbar.vue   # K线工具栏
    │   ├── backtest/
    │   │   ├── BacktestForm.vue   # 回测参数表单
    │   │   ├── EquityCurve.vue    # 收益曲线
    │   │   └── TradeTable.vue     # 交易记录表
    │   └── common/
    │       ├── FundSearch.vue     # 基金搜索
    │       └── NavTable.vue       # 净值表格
    ├── composables/               # 组合式函数
    │   ├── useKline.ts            # K线数据加载与转换
    │   └── useIndicator.ts        # 指标计算参数管理
    ├── utils/
    │   ├── format.ts              # 数字/日期格式化
    │   └── theme.ts               # 暗黑模式管理
    └── styles/
        ├── variables.css           # CSS 变量（亮/暗主题）
        └── global.css
```

### 5.2 后端项目结构

```
owl-server/
├── main.py                       # FastAPI 入口
├── requirements.txt
├── alembic/                      # 数据库迁移
├── config/
│   └── settings.py               # 配置管理
├── api/
│   ├── auth.py                   # 认证接口
│   ├── fund.py                   # 基金/净值接口
│   ├── kline.py                  # K线/指标接口
│   ├── strategy.py               # 策略接口
│   ├── backtest.py               # 回测接口
│   ├── signal.py                 # 信号接口
│   ├── portfolio.py              # 持仓接口
│   └── system.py                 # 系统管理接口
├── services/
│   ├── collector/                # 采集服务
│   │   ├── scheduler.py          # 调度器
│   │   ├── sources/              # 数据源适配器
│   │   │   ├── base.py
│   │   │   ├── eastmoney.py
│   │   │   └── tiantian.py
│   │   └── validator.py          # 数据校验
│   ├── indicator/                # 指标计算
│   │   ├── engine.py             # TA-Lib 计算引擎
│   │   └── presets.py            # 预设指标配置
│   ├── backtest/                 # 回测引擎
│   │   ├── engine.py             # 回测核心逻辑
│   │   ├── fee_model.py          # 费用模型
│   │   └── sandbox.py            # 策略沙箱
│   ├── signal/                   # 信号服务
│   │   ├── generator.py          # 信号生成
│   │   └── pusher/               # 推送渠道
│   └── portfolio/                # 持仓服务
├── models/                       # SQLAlchemy 模型
├── schemas/                      # Pydantic 请求/响应模型
└── utils/
    ├── calendar.py               # 交易日历
    └── security.py               # JWT / 加密工具
```

---

## 六、数据模型详细设计

### 6.1 核心实体关系（ER图）

```
┌──────────┐     ┌──────────────┐     ┌──────────────┐
│   user   │1───<│ user_watch   │>──1 │  fund_info   │
│          │1───<│ user_portfolio│>──1 │              │
│          │1───<│  strategy    │     │              │1───< nav_history
│          │1───<│   signal     │>──1 │              │1───< fund_status_log
│          │1───<│ push_config  │     └──────────────┘
└──────────┘     └──────────────┘
     │                │
     │           ┌────┴─────────┐
     │           │              │
     │           v              v
     │    ┌──────────────┐ ┌──────────────┐
     │    │signal_rule   │ │backtest_     │
     │    │              │ │  result      │
     │    └──────────────┘ └──────┬───────┘
     │                           │1───< trade_record
     │                           
┌────┴──────┐                    
│user_      │1───< share_change  
│portfolio  │                    
└───────────┘                    

┌────────────────┐
│ trade_calendar │  独立表，无外键关联
│ collect_task   │  独立表
│ system_log     │  独立表
└────────────────┘
```

### 6.2 通用字段约定

> 以下所有表均包含通用审计字段，表结构中不再重复列出：

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | BIGINT AUTO_INCREMENT | 主键，自增 |
| created_at | DATETIME NOT NULL DEFAULT NOW() | 创建时间 |
| updated_at | DATETIME NOT NULL DEFAULT NOW() ON UPDATE NOW() | 更新时间 |
| is_deleted | TINYINT NOT NULL DEFAULT 0 | 软删除标记：0=正常，1=已删除 |

---

### 6.3 用户与认证模块

#### 6.3.1 `user` — 用户表

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | BIGINT | PK, AUTO | 主键 |
| username | VARCHAR(50) | UNIQUE, NOT NULL | 用户名 |
| email | VARCHAR(100) | UNIQUE, NULLABLE | 邮箱 |
| phone | VARCHAR(20) | UNIQUE, NULLABLE | 手机号（加密存储） |
| password_hash | VARCHAR(255) | NOT NULL | bcrypt 密码哈希 |
| nickname | VARCHAR(50) | NULLABLE | 昵称 |
| avatar_url | VARCHAR(500) | NULLABLE | 头像URL |
| role | ENUM('user','admin') | NOT NULL DEFAULT 'user' | 角色 |
| status | ENUM('active','disabled') | NOT NULL DEFAULT 'active' | 账号状态 |
| last_login_at | DATETIME | NULLABLE | 最后登录时间 |
| last_login_ip | VARCHAR(45) | NULLABLE | 最后登录IP |
| theme_preference | ENUM('light','dark','system') | DEFAULT 'system' | 主题偏好 |
| rise_fall_mode | ENUM('cn','intl') | DEFAULT 'cn' | 涨跌配色：cn=红涨绿跌，intl=绿涨红跌 |
| timezone | VARCHAR(50) | DEFAULT 'Asia/Shanghai' | 时区 |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |
| is_deleted | TINYINT | DEFAULT 0 | 软删除 |

**索引**：
| 索引名 | 字段 | 类型 | 说明 |
|--------|------|------|------|
| uk_username | username | UNIQUE | 用户名唯一 |
| uk_email | email | UNIQUE | 邮箱唯一 |

---

### 6.4 基金数据模块

#### 6.4.1 `fund_info` — 基金基础信息表

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | BIGINT | PK, AUTO | 主键 |
| fund_code | VARCHAR(10) | UNIQUE, NOT NULL | 基金代码（如 000001） |
| fund_name | VARCHAR(100) | NOT NULL | 基金名称 |
| fund_short_name | VARCHAR(50) | NULLABLE | 基金简称 |
| pinyin_abbr | VARCHAR(20) | NULLABLE | 拼音首字母缩写（用于搜索） |
| fund_type | ENUM('stock','mixed','bond','index','qdii','fof','money','commodity','reit','other') | NOT NULL | 基金类型 |
| fund_style | VARCHAR(50) | NULLABLE | 投资风格（价值/成长/平衡） |
| benchmark | VARCHAR(200) | NULLABLE | 业绩比较基准 |
| manager | VARCHAR(50) | NULLABLE | 基金经理 |
| manage_date | DATE | NULLABLE | 基金经理任职日期 |
| company | VARCHAR(100) | NULLABLE | 基金公司 |
| establish_date | DATE | NULLABLE | 成立日期 |
| size | DECIMAL(18,2) | NULLABLE | 基金规模（亿元） |
| size_date | DATE | NULLABLE | 规模统计截止日 |
| fee_rate_purchase | DECIMAL(6,4) | DEFAULT 0 | 申购费率（%） |
| fee_rate_purchase_discount | DECIMAL(6,4) | NULLABLE | 折扣申购费率（一折等） |
| fee_rate_redeem | JSON | NULLABLE | 赎回费率阶梯，格式见下方 |
| fee_rate_manage | DECIMAL(6,4) | DEFAULT 0 | 管理费率（年%，每日计提） |
| fee_rate_custody | DECIMAL(6,4) | DEFAULT 0 | 托管费率（年%，每日计提） |
| fee_rate_service | DECIMAL(6,4) | DEFAULT 0 | 销售服务费率（年%） |
| min_buy_amount | DECIMAL(18,2) | DEFAULT 10 | 最低申购金额（元） |
| max_buy_amount | DECIMAL(18,2) | NULLABLE | 单日申购上限（元），NULL=无限制 |
| min_hold_amount | DECIMAL(18,2) | NULLABLE | 最低持有金额 |
| status | ENUM('normal','suspend_buy','suspend_all','liquidating','delisted') | NOT NULL DEFAULT 'normal' | 基金状态 |
| is_qdii | TINYINT | DEFAULT 0 | 是否QDII基金 |
| confirm_days | TINYINT | DEFAULT 1 | 份额确认天数（T+1/T+2） |
| dividend_method | ENUM('cash','reinvest','both') | DEFAULT 'both' | 默认分红方式 |
| nav_last | DECIMAL(10,4) | NULLABLE | 最新单位净值（冗余缓存） |
| nav_date_last | DATE | NULLABLE | 最新净值日期（冗余缓存） |
| nav_updated_at | DATETIME | NULLABLE | 最新净值采集时间 |
| data_source | VARCHAR(50) | NULLABLE | 主要数据来源标识 |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |
| is_deleted | TINYINT | DEFAULT 0 | 软删除 |

**赎回费率阶梯 JSON 格式**：
```json
[
  {"holding_days": 0,   "fee_rate": 0.015, "label": "持有<7天"},
  {"holding_days": 7,   "fee_rate": 0.005, "label": "7天≤持有<30天"},
  {"holding_days": 30,  "fee_rate": 0.0075,"label": "30天≤持有<365天"},
  {"holding_days": 365, "fee_rate": 0.005, "label": "365天≤持有<730天"},
  {"holding_days": 730, "fee_rate": 0,     "label": "持有≥730天"}
]
```

**索引**：
| 索引名 | 字段 | 类型 | 说明 |
|--------|------|------|------|
| uk_fund_code | fund_code | UNIQUE | 基金代码唯一 |
| idx_fund_type | fund_type | NORMAL | 按类型筛选 |
| idx_pinyin | pinyin_abbr | NORMAL | 拼音搜索 |
| idx_status | status | NORMAL | 按状态筛选 |

---

#### 6.4.2 `nav_history` — 净值历史表（时序核心表）

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | BIGINT | PK, AUTO | 主键 |
| fund_code | VARCHAR(10) | NOT NULL | 基金代码，FK → fund_info.fund_code |
| nav_date | DATE | NOT NULL | 净值日期 |
| nav | DECIMAL(10,4) | NOT NULL | 单位净值 |
| acc_nav | DECIMAL(10,4) | NOT NULL | 累计净值 |
| daily_return | DECIMAL(10,6) | NULLABLE | 日涨跌幅（小数，0.01表示1%） |
| weekly_return | DECIMAL(10,6) | NULLABLE | 周涨跌幅 |
| monthly_return | DECIMAL(10,6) | NULLABLE | 月涨跌幅 |
| nav_type | ENUM('confirmed','estimated') | DEFAULT 'confirmed' | 净值类型：确认值/估值 |
| source | VARCHAR(50) | NULLABLE | 数据来源（eastmoney/tiantian/sina/akshare） |
| is_verified | TINYINT | DEFAULT 0 | 是否已校验通过 |
| is_adjusted | TINYINT | DEFAULT 0 | 是否人工调整过 |
| adjust_reason | VARCHAR(500) | NULLABLE | 调整原因 |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |
| is_deleted | TINYINT | DEFAULT 0 | 软删除 |

**索引**：
| 索引名 | 字段 | 类型 | 说明 |
|--------|------|------|------|
| uk_fund_date | (fund_code, nav_date) | UNIQUE | 同一基金同日唯一 |
| idx_nav_date | nav_date | NORMAL | 按日期批量查询 |
| idx_fund_date_range | (fund_code, nav_date DESC) | NORMAL | 按基金+日期倒序（K线查询） |

> **存储建议**：如使用 TimescaleDB，将此表创建为 Hypertable，按 `nav_date` 分区，每个分区约3个月数据。预估数据量：10,000只基金 × 250交易日 × 10年 = 2500万行。

---

#### 6.4.3 `fund_status_log` — 基金状态变更日志

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | BIGINT | PK, AUTO | 主键 |
| fund_code | VARCHAR(10) | NOT NULL | 基金代码 |
| old_status | VARCHAR(20) | NULLABLE | 变更前状态 |
| new_status | VARCHAR(20) | NOT NULL | 变更后状态 |
| limit_amount | DECIMAL(18,2) | NULLABLE | 限购金额（限购时有效） |
| effective_date | DATE | NOT NULL | 生效日期 |
| source | VARCHAR(50) | NULLABLE | 信息来源 |
| remark | VARCHAR(500) | NULLABLE | 备注 |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |

**索引**：
| 索引名 | 字段 | 类型 | 说明 |
|--------|------|------|------|
| idx_fund_effective | (fund_code, effective_date DESC) | NORMAL | 按基金+日期查询 |

---

#### 6.4.4 `trade_calendar` — 交易日历

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | BIGINT | PK, AUTO | 主键 |
| date | DATE | NOT NULL | 日期 |
| is_trading_day | TINYINT | NOT NULL | 是否交易日：1=是，0=否 |
| market | ENUM('CN','HK','US') | NOT NULL DEFAULT 'CN' | 市场标识 |
| reason | VARCHAR(50) | NULLABLE | 非交易日原因（周末/节假日名称） |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |

**索引**：
| 索引名 | 字段 | 类型 | 说明 |
|--------|------|------|------|
| uk_date_market | (date, market) | UNIQUE | 日期+市场唯一 |
| idx_market_trading | (market, is_trading_day, date) | NORMAL | 按市场查询交易日 |

---

### 6.5 用户业务模块

#### 6.5.1 `user_watch` — 用户关注基金池

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | BIGINT | PK, AUTO | 主键 |
| user_id | BIGINT | NOT NULL, FK → user.id | 用户ID |
| fund_code | VARCHAR(10) | NOT NULL, FK → fund_info.fund_code | 基金代码 |
| group_name | VARCHAR(50) | DEFAULT '默认分组' | 分组名称 |
| sort_order | INT | DEFAULT 0 | 排序权重 |
| remark | VARCHAR(200) | NULLABLE | 个人备注 |
| created_at | DATETIME | NOT NULL | 添加时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |
| is_deleted | TINYINT | DEFAULT 0 | 软删除 |

**索引**：
| 索引名 | 字段 | 类型 | 说明 |
|--------|------|------|------|
| uk_user_fund | (user_id, fund_code) | UNIQUE | 用户不可重复关注 |
| idx_user_group | (user_id, group_name) | NORMAL | 按分组查询 |

---

#### 6.5.2 `user_portfolio` — 用户持仓表

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | BIGINT | PK, AUTO | 主键 |
| user_id | BIGINT | NOT NULL, FK → user.id | 用户ID |
| fund_code | VARCHAR(10) | NOT NULL, FK → fund_info.fund_code | 基金代码 |
| fund_name | VARCHAR(100) | NULLABLE | 基金名称（冗余，防基金信息变更） |
| shares | DECIMAL(18,2) | NOT NULL | 当前持有份额 |
| cost_price | DECIMAL(10,4) | NOT NULL | 持仓成本单价（加权平均） |
| total_cost | DECIMAL(18,2) | NOT NULL | 持仓总成本金额 |
| buy_date | DATE | NOT NULL | 首次买入日期 |
| last_trade_date | DATE | NULLABLE | 最近交易日期 |
| dividend_method | ENUM('cash','reinvest') | DEFAULT 'reinvest' | 分红方式 |
| target_profit_rate | DECIMAL(6,4) | NULLABLE | 止盈目标收益率 |
| stop_loss_rate | DECIMAL(6,4) | NULLABLE | 止损回撤率 |
| status | ENUM('holding','cleared') | NOT NULL DEFAULT 'holding' | 持仓状态 |
| nav_last | DECIMAL(10,4) | NULLABLE | 最新净值（冗余缓存） |
| market_value | DECIMAL(18,2) | NULLABLE | 最新市值（冗余缓存） |
| floating_pnl | DECIMAL(18,2) | NULLABLE | 浮动盈亏金额（冗余缓存） |
| floating_pnl_rate | DECIMAL(10,6) | NULLABLE | 浮动盈亏比例（冗余缓存） |
| data_source | ENUM('manual','csv','broker','email') | DEFAULT 'manual' | 数据来源 |
| source_detail | VARCHAR(200) | NULLABLE | 来源详情（券商名/文件名） |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |
| is_deleted | TINYINT | DEFAULT 0 | 软删除 |

**索引**：
| 索引名 | 字段 | 类型 | 说明 |
|--------|------|------|------|
| idx_user_fund_status | (user_id, fund_code, status) | NORMAL | 用户持仓查询 |
| idx_user_status | (user_id, status) | NORMAL | 按持仓状态筛选 |

---

#### 6.5.3 `share_change` — 份额变动记录

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | BIGINT | PK, AUTO | 主键 |
| portfolio_id | BIGINT | NOT NULL, FK → user_portfolio.id | 持仓ID |
| user_id | BIGINT | NOT NULL, FK → user.id | 用户ID（冗余，方便查询） |
| fund_code | VARCHAR(10) | NOT NULL | 基金代码（冗余） |
| change_date | DATE | NOT NULL | 变动日期 |
| change_type | ENUM('buy','sell','dividend_reinvest','dividend_cash','split','merge','adjust') | NOT NULL | 变动类型 |
| shares_change | DECIMAL(18,2) | NOT NULL | 份额变动量（正=增加，负=减少） |
| shares_after | DECIMAL(18,2) | NOT NULL | 变动后份额 |
| nav | DECIMAL(10,4) | NOT NULL | 成交净值 |
| amount | DECIMAL(18,2) | NOT NULL | 成交金额 |
| fee_purchase | DECIMAL(18,2) | DEFAULT 0 | 申购手续费 |
| fee_redeem | DECIMAL(18,2) | DEFAULT 0 | 赎回手续费 |
| fee_total | DECIMAL(18,2) | DEFAULT 0 | 总手续费 |
| confirm_date | DATE | NULLABLE | 份额确认日期（T+N） |
| remark | VARCHAR(200) | NULLABLE | 备注 |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |
| is_deleted | TINYINT | DEFAULT 0 | 软删除 |

**索引**：
| 索引名 | 字段 | 类型 | 说明 |
|--------|------|------|------|
| idx_portfolio_date | (portfolio_id, change_date DESC) | NORMAL | 按持仓+日期查询 |
| idx_user_fund_date | (user_id, fund_code, change_date DESC) | NORMAL | 按用户+基金查询变动 |

---

### 6.6 策略与回测模块

#### 6.6.1 `strategy` — 策略定义表

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | BIGINT | PK, AUTO | 主键 |
| user_id | BIGINT | NOT NULL, FK → user.id | 用户ID |
| strategy_name | VARCHAR(100) | NOT NULL | 策略名称 |
| strategy_type | ENUM('dca','ma_cross','momentum','valuation','custom','combo') | NOT NULL | 策略类型 |
| description | TEXT | NULLABLE | 策略描述 |
| params | JSON | NOT NULL | 策略参数，格式见下方 |
| script | TEXT | NULLABLE | 自定义策略Python脚本 |
| script_checksum | VARCHAR(64) | NULLABLE | 脚本SHA256校验和 |
| version | INT | NOT NULL DEFAULT 1 | 版本号 |
| parent_version_id | BIGINT | NULLABLE, FK → strategy.id | 上一版本ID |
| is_active | TINYINT | DEFAULT 1 | 是否启用 |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |
| is_deleted | TINYINT | DEFAULT 0 | 软删除 |

**策略参数 JSON 格式示例**：
```json
{
  "fast_period": 5,
  "slow_period": 20,
  "ma_type": "SMA",
  "buy_condition": "golden_cross",
  "sell_condition": "death_cross",
  "position_ratio": 0.3,
  "stop_profit_rate": 0.15,
  "stop_loss_rate": -0.10
}
```

**索引**：
| 索引名 | 字段 | 类型 | 说明 |
|--------|------|------|------|
| idx_user_type | (user_id, strategy_type) | NORMAL | 按用户+类型查询 |
| idx_user_active | (user_id, is_active) | NORMAL | 查询用户启用的策略 |

---

#### 6.6.2 `backtest_result` — 回测结果表

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | BIGINT | PK, AUTO | 主键 |
| strategy_id | BIGINT | NOT NULL, FK → strategy.id | 策略ID |
| user_id | BIGINT | NOT NULL, FK → user.id | 用户ID |
| fund_code | VARCHAR(10) | NOT NULL | 回测基金代码 |
| start_date | DATE | NOT NULL | 回测起始日期 |
| end_date | DATE | NOT NULL | 回测结束日期 |
| initial_capital | DECIMAL(18,2) | NOT NULL | 初始资金 |
| final_capital | DECIMAL(18,2) | NOT NULL | 最终资金 |
| total_return | DECIMAL(10,6) | NOT NULL | 累计收益率 |
| annual_return | DECIMAL(10,6) | NULLABLE | 年化收益率 |
| max_drawdown | DECIMAL(10,6) | NULLABLE | 最大回撤率 |
| max_drawdown_start | DATE | NULLABLE | 最大回撤起始日 |
| max_drawdown_end | DATE | NULLABLE | 最大回撤结束日 |
| sharpe_ratio | DECIMAL(10,4) | NULLABLE | 夏普比率 |
| calmar_ratio | DECIMAL(10,4) | NULLABLE | 卡尔玛比率 |
| volatility | DECIMAL(10,6) | NULLABLE | 年化波动率 |
| win_rate | DECIMAL(10,6) | NULLABLE | 胜率 |
| profit_loss_ratio | DECIMAL(10,4) | NULLABLE | 盈亏比 |
| trade_count | INT | DEFAULT 0 | 交易次数 |
| buy_count | INT | DEFAULT 0 | 买入次数 |
| sell_count | INT | DEFAULT 0 | 卖出次数 |
| fee_total | DECIMAL(18,2) | DEFAULT 0 | 总手续费 |
| benchmark_code | VARCHAR(10) | NULLABLE | 基准代码（如 000300） |
| benchmark_return | DECIMAL(10,6) | NULLABLE | 基准收益率 |
| excess_return | DECIMAL(10,6) | NULLABLE | 超额收益 |
| params_snapshot | JSON | NOT NULL | 回测时策略参数快照 |
| equity_curve | JSON | NULLABLE | 收益曲线数据（日期+净值序列，压缩存储） |
| drawdown_curve | JSON | NULLABLE | 回撤曲线数据 |
| monthly_returns | JSON | NULLABLE | 月度收益矩阵 |
| status | ENUM('running','completed','failed') | NOT NULL DEFAULT 'running' | 回测状态 |
| error_message | TEXT | NULLABLE | 失败原因 |
| duration_ms | INT | NULLABLE | 回测耗时（毫秒） |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |
| is_deleted | TINYINT | DEFAULT 0 | 软删除 |

**索引**：
| 索引名 | 字段 | 类型 | 说明 |
|--------|------|------|------|
| idx_strategy_id | (strategy_id) | NORMAL | 按策略查回测 |
| idx_user_created | (user_id, created_at DESC) | NORMAL | 用户回测历史列表 |

---

#### 6.6.3 `trade_record` — 回测交易记录

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | BIGINT | PK, AUTO | 主键 |
| backtest_id | BIGINT | NOT NULL, FK → backtest_result.id | 回测ID |
| signal_date | DATE | NOT NULL | 信号触发日期 |
| trade_date | DATE | NOT NULL | 实际成交日期（T+N） |
| fund_code | VARCHAR(10) | NOT NULL | 基金代码 |
| direction | ENUM('buy','sell') | NOT NULL | 交易方向 |
| nav | DECIMAL(10,4) | NOT NULL | 成交净值 |
| shares | DECIMAL(18,2) | NOT NULL | 成交份额 |
| amount | DECIMAL(18,2) | NOT NULL | 成交金额 |
| fee_purchase | DECIMAL(18,2) | DEFAULT 0 | 申购费 |
| fee_redeem | DECIMAL(18,2) | DEFAULT 0 | 赎回费 |
| fee_total | DECIMAL(18,2) | DEFAULT 0 | 总手续费 |
| shares_after | DECIMAL(18,2) | NOT NULL | 成交后持有份额 |
| cash_after | DECIMAL(18,2) | NOT NULL | 成交后现金余额 |
| status | ENUM('filled','rejected','partial') | NOT NULL DEFAULT 'filled' | 成交状态 |
| reject_reason | VARCHAR(200) | NULLABLE | 拒绝原因（限购/暂停申购等） |
| signal_reason | VARCHAR(500) | NULLABLE | 信号触发原因 |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |

**索引**：
| 索引名 | 字段 | 类型 | 说明 |
|--------|------|------|------|
| idx_backtest_date | (backtest_id, trade_date) | NORMAL | 回测交易记录查询 |
| idx_backtest_direction | (backtest_id, direction) | NORMAL | 按方向筛选 |

---

### 6.7 信号模块

#### 6.7.1 `signal_rule` — 信号规则表

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | BIGINT | PK, AUTO | 主键 |
| strategy_id | BIGINT | NOT NULL, FK → strategy.id | 策略ID |
| user_id | BIGINT | NOT NULL, FK → user.id | 用户ID |
| fund_code | VARCHAR(10) | NOT NULL | 关联基金代码 |
| rule_name | VARCHAR(100) | NOT NULL | 规则名称 |
| rule_type | ENUM('ma_cross','macd_cross','kdj_cross','rsi_over','boll_break','valuation','dca','stop_profit_loss','custom') | NOT NULL | 规则类型 |
| rule_params | JSON | NOT NULL | 规则参数 |
| buy_condition | TEXT | NULLABLE | 买入条件表达式 |
| sell_condition | TEXT | NULLABLE | 卖出条件表达式 |
| push_channels | JSON | NULLABLE | 推送渠道配置 |
| cooldown_minutes | INT | DEFAULT 60 | 同基金同方向信号冷却期（分钟） |
| signal_strength_rule | JSON | NULLABLE | 信号强度判定规则 |
| is_active | TINYINT | DEFAULT 1 | 是否启用 |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |
| is_deleted | TINYINT | DEFAULT 0 | 软删除 |

**推送渠道 JSON 格式**：
```json
{
  "in_app": true,
  "email": {"enabled": true, "address": "user@example.com"},
  "wechat": {"enabled": true, "key": "SCKEYxxx"},
  "dingtalk": {"enabled": false, "webhook": ""},
  "feishu": {"enabled": false, "webhook": ""}
}
```

**索引**：
| 索引名 | 字段 | 类型 | 说明 |
|--------|------|------|------|
| idx_user_active | (user_id, is_active) | NORMAL | 查询用户启用的规则 |
| idx_strategy | (strategy_id) | NORMAL | 按策略查规则 |

---

#### 6.7.2 `signal` — 信号记录表

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | BIGINT | PK, AUTO | 主键 |
| user_id | BIGINT | NOT NULL, FK → user.id | 用户ID |
| fund_code | VARCHAR(10) | NOT NULL | 基金代码 |
| fund_name | VARCHAR(100) | NULLABLE | 基金名称（冗余） |
| rule_id | BIGINT | NULLABLE, FK → signal_rule.id | 规则ID |
| strategy_id | BIGINT | NULLABLE, FK → strategy.id | 策略ID |
| signal_type | ENUM('ma_cross','macd_cross','kdj_cross','rsi_over','boll_break','valuation','dca','stop_profit','stop_loss','custom') | NOT NULL | 信号类型 |
| direction | ENUM('buy','sell') | NOT NULL | 信号方向 |
| strength | ENUM('strong','medium','weak') | DEFAULT 'medium' | 信号强度 |
| trigger_nav | DECIMAL(10,4) | NOT NULL | 触发时净值 |
| trigger_date | DATE | NOT NULL | 触发日期 |
| trigger_time | DATETIME | NOT NULL | 精确触发时间 |
| reason | TEXT | NOT NULL | 信号原因描述 |
| indicator_snapshot | JSON | NULLABLE | 触发时指标快照 |
| expires_at | DATETIME | NULLABLE | 信号过期时间 |
| status | ENUM('pending','executed','ignored','expired') | NOT NULL DEFAULT 'pending' | 信号状态 |
| executed_at | DATETIME | NULLABLE | 执行时间 |
| executed_nav | DECIMAL(10,4) | NULLABLE | 执行时净值 |
| executed_profit_rate | DECIMAL(10,6) | NULLABLE | 执行后后续收益率（回溯计算） |
| push_status | JSON | NULLABLE | 各渠道推送状态 |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |
| is_deleted | TINYINT | DEFAULT 0 | 软删除 |

**指标快照 JSON 格式**：
```json
{
  "ma5": 1.2345,
  "ma20": 1.2100,
  "dif": 0.0120,
  "dea": 0.0080,
  "rsi14": 32.5,
  "prev_ma5": 1.2200,
  "prev_ma20": 1.2150
}
```

**索引**：
| 索引名 | 字段 | 类型 | 说明 |
|--------|------|------|------|
| idx_user_status_date | (user_id, status, trigger_date DESC) | NORMAL | 信号列表分页查询 |
| idx_user_fund | (user_id, fund_code) | NORMAL | 按基金查信号 |
| idx_trigger_date | (trigger_date DESC) | NORMAL | 按日期查询 |
| idx_expires | (status, expires_at) | NORMAL | 过期信号扫描 |

---

#### 6.7.3 `push_config` — 推送配置表

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | BIGINT | PK, AUTO | 主键 |
| user_id | BIGINT | NOT NULL, FK → user.id | 用户ID |
| channel | ENUM('in_app','email','wechat','dingtalk','feishu') | NOT NULL | 推送渠道 |
| is_enabled | TINYINT | DEFAULT 0 | 是否启用 |
| config | JSON | NULLABLE | 渠道配置（密钥/webhook等，加密存储） |
| dnd_start | TIME | NULLABLE | 免打扰开始时间 |
| dnd_end | TIME | NULLABLE | 免打扰结束时间 |
| rate_limit | INT | DEFAULT 10 | 每小时推送上限 |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |

**索引**：
| 索引名 | 字段 | 类型 | 说明 |
|--------|------|------|------|
| uk_user_channel | (user_id, channel) | UNIQUE | 每用户每渠道一条配置 |

---

### 6.8 系统管理模块

#### 6.8.1 `collect_task` — 采集任务记录

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | BIGINT | PK, AUTO | 主键 |
| task_type | ENUM('daily','backfill','manual') | NOT NULL | 任务类型 |
| fund_code | VARCHAR(10) | NULLABLE | 基金代码，NULL=全量采集 |
| fund_codes_count | INT | DEFAULT 0 | 涉及基金数量 |
| start_date | DATE | NULLABLE | 采集起始日期（补采时有效） |
| end_date | DATE | NULLABLE | 采集结束日期 |
| source | VARCHAR(50) | NULLABLE | 数据源 |
| status | ENUM('pending','running','completed','failed','partial') | NOT NULL | 任务状态 |
| total_count | INT | DEFAULT 0 | 总记录数 |
| success_count | INT | DEFAULT 0 | 成功数 |
| fail_count | INT | DEFAULT 0 | 失败数 |
| skip_count | INT | DEFAULT 0 | 跳过数（已存在） |
| error_message | TEXT | NULLABLE | 失败原因 |
| started_at | DATETIME | NULLABLE | 开始时间 |
| finished_at | DATETIME | NULLABLE | 完成时间 |
| duration_ms | INT | NULLABLE | 耗时（毫秒） |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |

**索引**：
| 索引名 | 字段 | 类型 | 说明 |
|--------|------|------|------|
| idx_status_created | (status, created_at DESC) | NORMAL | 任务监控面板查询 |
| idx_type_created | (task_type, created_at DESC) | NORMAL | 按类型查询 |

---

#### 6.8.2 `system_log` — 系统操作日志

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | BIGINT | PK, AUTO | 主键 |
| user_id | BIGINT | NULLABLE | 操作用户ID |
| module | ENUM('collect','indicator','backtest','signal','portfolio','auth','system') | NOT NULL | 功能模块 |
| action | VARCHAR(100) | NOT NULL | 操作类型（collect_nav/compute_indicator/run_backtest/push_signal…） |
| target_type | VARCHAR(50) | NULLABLE | 操作对象类型 |
| target_id | VARCHAR(100) | NULLABLE | 操作对象ID |
| level | ENUM('debug','info','warn','error') | NOT NULL DEFAULT 'info' | 日志级别 |
| message | TEXT | NOT NULL | 日志内容 |
| detail | JSON | NULLABLE | 详细信息 |
| ip_address | VARCHAR(45) | NULLABLE | 请求IP |
| user_agent | VARCHAR(500) | NULLABLE | 请求UA |
| duration_ms | INT | NULLABLE | 操作耗时（毫秒） |
| created_at | DATETIME | NOT NULL | 创建时间 |

**索引**：
| 索引名 | 字段 | 类型 | 说明 |
|--------|------|------|------|
| idx_module_level | (module, level, created_at DESC) | NORMAL | 按模块+级别查询 |
| idx_user_created | (user_id, created_at DESC) | NORMAL | 按用户查询 |
| idx_created | (created_at DESC) | NORMAL | 按时间查询 |

> **存储策略**：日志表建议按月分区，保留6个月热数据，6个月以上归档至冷存储。

---

### 6.9 数据字典汇总

#### 枚举值速查

| 字段 | 枚举值 | 含义 |
|------|--------|------|
| fund_type | stock / mixed / bond / index / qdii / fof / money / commodity / reit / other | 股票型/混合型/债券型/指数型/QDII/FOF/货币型/商品型/REITs/其他 |
| fund status | normal / suspend_buy / suspend_all / liquidating / delisted | 正常/暂停申购/暂停申赎/清盘中/已退市 |
| nav_type | confirmed / estimated | 确认净值/估值 |
| change_type | buy / sell / dividend_reinvest / dividend_cash / split / merge / adjust | 申购/赎回/分红再投/分红现金/拆分/合并/人工调整 |
| strategy_type | dca / ma_cross / momentum / valuation / custom / combo | 定投/均线交叉/动量/估值/自定义/组合 |
| signal_type | ma_cross / macd_cross / kdj_cross / rsi_over / boll_break / valuation / dca / stop_profit / stop_loss / custom | MA交叉/MACD交叉/KDJ交叉/RSI超买超卖/布林突破/估值/定投/止盈/止损/自定义 |
| signal direction | buy / sell | 买入/卖出 |
| signal strength | strong / medium / weak | 强/中/弱 |
| signal status | pending / executed / ignored / expired | 待处理/已执行/已忽略/已过期 |
| trade direction | buy / sell | 买入/卖出 |
| trade status | filled / rejected / partial | 已成交/已拒绝/部分成交 |
| push channel | in_app / email / wechat / dingtalk / feishu | 站内/邮件/微信/钉钉/飞书 |
| log level | debug / info / warn / error | 调试/信息/警告/错误 |
| portfolio status | holding / cleared | 持有/已清仓 |

#### 金额与精度约定

| 数据项 | 类型 | 精度 | 说明 |
|--------|------|------|------|
| 基金净值 | DECIMAL(10,4) | 4位小数 | 如 1.2345 |
| 涨跌幅/收益率 | DECIMAL(10,6) | 6位小数 | 如 0.012345 = 1.2345% |
| 份额 | DECIMAL(18,2) | 2位小数 | 如 1000.00 份 |
| 金额 | DECIMAL(18,2) | 2位小数 | 如 50000.00 元 |
| 费率 | DECIMAL(6,4) | 4位小数 | 如 0.0015 = 0.15% |
| 比率指标(夏普等) | DECIMAL(10,4) | 4位小数 | 如 1.2345 |

---

## 七、接口设计概要

### 7.1 RESTful API 列表

> **通用约定**：
> - 列表接口统一支持 `?page=1&page_size=20&sort_by=created_at&order=desc` 分页排序参数
> - 所有接口需 `Authorization: Bearer <token>` 头鉴权
> - 响应格式统一为 `{ "code": 0, "msg": "ok", "data": {...}, "total": 100 }`

| 模块 | 方法 | 路径 | 说明 |
|------|------|------|------|
| 认证 | POST | /api/auth/register | 用户注册 |
| 认证 | POST | /api/auth/login | 用户登录 |
| 认证 | POST | /api/auth/refresh | 刷新Token |
| 净值 | GET | /api/funds | 获取基金列表（支持搜索/分类筛选） |
| 净值 | GET | /api/funds/{code} | 获取基金详情 |
| 净值 | GET | /api/funds/{code}/nav | 获取净值历史（?start_date=&end_date=） |
| 净值 | POST | /api/funds/{code}/collect | 手动触发采集 |
| 净值 | POST | /api/funds/{code}/backfill | 历史数据补采（?start_date=&end_date=） |
| K线 | GET | /api/funds/{code}/kline | 获取K线数据（?period=daily&start=&end=） |
| K线 | GET | /api/funds/{code}/indicators | 获取技术指标数据（?indicators=ma,macd&params=...） |
| K线 | GET | /api/funds/{code}/compare | 多基金对比数据（?codes=000001,000002） |
| 策略 | GET | /api/strategies | 策略列表 |
| 策略 | POST | /api/strategies | 创建策略 |
| 策略 | GET | /api/strategies/{id} | 获取策略详情 |
| 策略 | PUT | /api/strategies/{id} | 更新策略 |
| 策略 | DELETE | /api/strategies/{id} | 删除策略 |
| 回测 | POST | /api/backtests | 发起回测 |
| 回测 | GET | /api/backtests/{id} | 获取回测结果 |
| 回测 | GET | /api/backtests/{id}/trades | 获取回测交易记录 |
| 信号 | GET | /api/signals | 信号列表（?fund_code=&status=&direction=） |
| 信号 | PUT | /api/signals/{id}/mark | 标记信号状态 |
| 信号 | GET | /api/signals/accuracy | 信号准确率统计 |
| 持仓 | GET | /api/portfolios | 持仓列表 |
| 持仓 | POST | /api/portfolios | 新增持仓 |
| 持仓 | PUT | /api/portfolios/{id} | 更新持仓 |
| 持仓 | DELETE | /api/portfolios/{id} | 删除持仓 |
| 持仓 | POST | /api/portfolios/import | 批量导入 |
| 持仓 | GET | /api/portfolios/analysis | 持仓分析 |
| 持仓 | GET | /api/portfolios/{id}/changes | 份额变动记录 |
| 系统 | GET | /api/system/calendar | 交易日历查询 |
| 系统 | GET | /api/system/tasks | 采集任务状态 |
| 系统 | GET | /api/system/logs | 系统日志 |

### 7.2 WebSocket 接口

| 路径 | 说明 |
|------|------|
| /ws/signals | 实时信号推送 |
| /ws/nav-update | 净值更新通知 |

---

## 八、里程碑计划

| 阶段 | 内容 | 预估周期 | 交付物 |
|------|------|----------|--------|
| M1 | 净值采集服务 + 数据库 + 基金池管理 + 交易日历 | 2 周 | 采集服务可运行，基金池CRUD，数据库建表 |
| M2 | K线图表 + 折线走势 + 技术指标(TA-Lib) + 净值列表 | 2 周 | K线页可交互，指标可切换 |
| M3 | 策略回测引擎 + T+1模拟 + 费用模型 + 结果展示 | 3 周 | 回测可执行，收益/回撤曲线可查看 |
| M4 | 买卖信号服务 + 多渠道推送 + 信号管理 | 2 周 | 信号自动生成，推送可触达 |
| M5 | 持仓管理 + 持仓分析 + 导入导出 | 2 周 | 持仓CRUD，盈亏实时计算 |
| M6 | 认证鉴权 + 暗黑模式 + 移动端适配 + 沙箱安全 | 2 周 | 全功能可用，安全加固完成 |
| M7 | 系统集成测试 + PM2部署 + Nginx配置 + 性能调优 | 1 周 | 生产环境可上线 |
| **合计** | | **14 周** | |

---

## 九、风险与应对

| 风险 | 影响 | 应对措施 |
|------|------|----------|
| 数据源接口变更/限流 | 采集中断 | 多数据源冗余 + 本地缓存兜底 |
| 净值数据异常（源头错误） | 分析结果偏差 | 异常检测 + 人工审核机制 |
| 回测过拟合 | 策略实盘失效 | 样本内外分离 + 多基金交叉验证 |
| 信号频繁触发 | 推送骚扰 | 信号去重 + 冷却期 + 免打扰设置 |
| 并发采集压力 | 系统资源耗尽 | 限流队列 + 采集任务串行化 |
| 用户自定义策略代码恶意执行 | 服务器安全威胁 | 沙箱隔离 + 超时终止 + 资源限制 |
| 基金暂停申购/限购未及时同步 | 回测结果失真 | 基金状态实时监控 + 状态变更日志 |
| QDII基金T+2净值延迟 | 信号时效性偏差 | 延迟基金特殊标记 + 信号延迟触发 |
| 基金清盘/合并 | 历史数据断裂 | 清盘基金归档 + 数据迁移 |

---

## 附录 A：术语表

| 术语 | 全称 | 说明 |
|------|------|------|
| NAV | Net Asset Value | 基金单位净值 |
| ACC NAV | Accumulated NAV | 累计净值 |
| MA | Moving Average | 移动平均线 |
| MACD | Moving Average Convergence Divergence | 指数平滑异同移动平均线 |
| KDJ | Stochastic Oscillator | 随机指标 |
| RSI | Relative Strength Index | 相对强弱指标 |
| BOLL | Bollinger Bands | 布林带 |
| 夏普比率 | Sharpe Ratio | 风险调整后收益指标 |
| 最大回撤 | Max Drawdown | 峰值到谷底的最大跌幅 |
| PE/PB | Price-to-Earnings / Price-to-Book | 市盈率/市净率 |

## 附录 B：参考数据源

| 数据源 | 接口方式 | 数据覆盖 | 备注 |
|--------|----------|----------|------|
| 天天基金 | HTTP API | 全市场基金 | 免费、稳定 |
| 东方财富 | HTTP API | 全市场基金 | 数据丰富 |
| 蛋卷基金 | HTTP API | 全市场基金 | 社区数据 |
| 新浪财经 | HTTP API | 全市场基金 | 历史数据完整 |
| AKShare | Python库 | 全市场基金 | 开源、接口统一 |
| Tushare | Python库 | 全市场基金 | 需注册积分 |

## 附录 C：TA-Lib 指标函数速查

### 安装与依赖

```bash
# 系统：需先安装 TA-Lib C 库
# Windows: 下载对应 wheel 文件 pip install TA_Lib‑0.4.28‑cp312‑cp312‑win_amd64.whl
# Linux:   wget https://github.com/ta-lib/ta-lib/releases/download/v0.4.0/ta-lib-0.4.0-src.tar.gz && ./configure && make && make install
pip install ta-lib-python pandas numpy
```

### 本系统使用的核心函数映射

| 指标 | TA-Lib 函数 | 输入参数 | 输出 | 使用场景 |
|------|-------------|----------|------|----------|
| MA（简单移动平均） | `talib.MA(close, timeperiod, matype=talib.MA_Type.SMA)` | close, period | 上界线 | 趋势判断、金叉死叉 |
| EMA（指数移动平均） | `talib.EMA(close, timeperiod)` | close, period | 平均线 | 短期趋势、MACD基础 |
| MACD | `talib.MACD(close, fastperiod, slowperiod, signalperiod)` | close, 12, 26, 9 | dif, dea, macd_hist | 趋势强弱、买卖信号 |
| KDJ（随机指标） | `talib.STOCH(high, low, close, fastk_period, slowk_period, slowd_period)` | H, L, C, 9, 3, 3 | k, d → j=2*k-d | 超买超卖、拐点信号 |
| RSI（相对强弱） | `talib.RSI(close, timeperiod)` | close, 14 | rsi | 超买超卖区间 |
| BOLL（布林带） | `talib.BBANDS(close, timeperiod, nbdevup, nbdevdn, matype)` | close, 20, 2, 2 | upper, middle, lower | 波动率、突破信号 |
| ATR（真实波幅） | `talib.ATR(high, low, close, timeperiod)` | H, L, C, 14 | atr | 止损位设置 |
| OBV（能量潮） | `talib.OBV(close, volume)` | close, volume | obv | 量价背离判断 |
| WILLR（威廉指标） | `talib.WILLR(high, low, close, timeperiod)` | H, L, C, 14 | willr | 超买超卖 |
| CCI（商品通道） | `talib.CCI(high, low, close, timeperiod)` | H, L, C, 14 | cci | 趋势与反转 |

### 调用示例

```python
import talib
import numpy as np
import pandas as pd

def compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    输入 DataFrame 需包含列: date, open, high, low, close, volume
    返回追加技术指标列后的 DataFrame
    """
    close = df['close'].values.astype(np.float64)
    high  = df['high'].values.astype(np.float64)
    low   = df['low'].values.astype(np.float64)
    volume = df['volume'].values.astype(np.float64) if 'volume' in df else None

    # MA
    for period in [5, 10, 20, 60, 120, 250]:
        df[f'ma{period}'] = talib.MA(close, timeperiod=period)

    # MACD
    df['dif'], df['dea'], df['macd_hist'] = talib.MACD(close, fastperiod=12, slowperiod=26, signalperiod=9)

    # KDJ
    df['k'], df['d'] = talib.STOCH(high, low, close, fastk_period=9, slowk_period=3, slowd_period=3)
    df['j'] = 2 * df['k'] - df['d']

    # RSI
    for period in [6, 12, 24]:
        df[f'rsi{period}'] = talib.RSI(close, timeperiod=period)

    # BOLL
    df['boll_upper'], df['boll_mid'], df['boll_lower'] = talib.BBANDS(
        close, timeperiod=20, nbdevup=2, nbdevdn=2
    )

    return df


def detect_golden_cross(df: pd.DataFrame, fast_period: int = 5, slow_period: int = 20) -> list:
    """
    检测 MA 金叉/死叉信号
    返回: [{'date': ..., 'type': 'golden_cross'|'death_cross', 'fast_ma': ..., 'slow_ma': ...}]
    """
    fast_col = f'ma{fast_period}'
    slow_col = f'ma{slow_period}'
    signals = []
    for i in range(1, len(df)):
        prev_diff = df[fast_col].iloc[i-1] - df[slow_col].iloc[i-1]
        curr_diff = df[fast_col].iloc[i] - df[slow_col].iloc[i]
        if prev_diff <= 0 and curr_diff > 0:
            signals.append({'date': df['date'].iloc[i], 'type': 'golden_cross',
                           'fast_ma': df[fast_col].iloc[i], 'slow_ma': df[slow_col].iloc[i]})
        elif prev_diff >= 0 and curr_diff < 0:
            signals.append({'date': df['date'].iloc[i], 'type': 'death_cross',
                           'fast_ma': df[fast_col].iloc[i], 'slow_ma': df[slow_col].iloc[i]})
    return signals
```

### 性能参考

| 数据量 | 指标数量 | 计算耗时 |
|--------|----------|----------|
| 1年日频 (~250条) | 全部10项 | < 5ms |
| 5年日频 (~1250条) | 全部10项 | < 10ms |
| 10年日频 (~2500条) | 全部10项 | < 20ms |
