# Agent 绘图评估

运行 `python3 -B -m unittest discover -s tests -p test_quality.py` 可复现路由与校验测试。补充运行 `python3 -B -m unittest discover -s tests -p test_intent_consistency.py` 检查交叉场景、组件职责、正文绑定及错误图源的发布保护。两组测试均不启动其他模型。

真实 Agent 评估时，每行开一个干净会话，只提供 request 与必要业务材料，隐藏其余列。按下列方式抽取第 N 行任务（从 1 开始）。

```sh
awk -F '\t' -v n=1 'NR==n+1 {print $1}' tests/evals/cases.tsv
```

修改、保护和定稿任务先在独立临时需求目录放入 flow-sequence.json、对应 PNG 和另一个对照图，记录文件哈希。模拟偏移时沿末段移动终点 4px。测试未知目标时只给待修副本移除连线目标。业务事实不足时允许询问，禁止补造数据。不要让被测 Agent 访问答案或用户真实文件。

逐行盲评模板、required、forbidden、visual、delivery。多图必须齐全，`-` 表示无需图形。未指定图种允许经独立评审认定能完整表达相同关系的替代视图，单独记录理由。检查最终图像、引用、修改范围和残留文件。错误被正确阻断与修复成功分开计数。

记录版本、模型、工具可用性、首次成功、修正轮数和最终结果。分别统计明确目标命中、场景选图命中、已验证事实数/要求事实数、错误拦截数/注入错误数、合法输入误拒数/合法输入数、目检通过数/已目检数、成功修复数/可修复失败数。缺失环境单列，不能记为通过。仅维护时执行。

第 48–60 行任务需要旧稿时，先从对应模板建立请求中的最小合法图，再按描述注入一个错误，保存未修改的对照。自交案例可用tests/test_diagram_delivery.py 中 test_route_self_crossing_blocks_publication 的折点。每行的业务材料并入 request，required 保留事实和关系，forbidden 包括不能改变的条件。点名时仅允许指定目标，未点名时按上文复核替代候选。
