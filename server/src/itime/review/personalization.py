"""Deterministic cues for recall. Topic matches never establish a personal fact."""

import re
from collections.abc import Iterable

from itime.ai.relevance import normalized_text
from itime.review.schemas import MemoryFields

TOPICS = {
    "学习": ("学习", "复习", "预习", "刷题", "练习", "作业", "课程", "备考", "考试", "背诵"),
    "数学": ("数学", "高数", "微积分", "线代", "线性代数", "概率论"),
    "外语": ("英语", "单词", "词汇", "外语", "听力", "口语", "四六级", "雅思", "托福"),
    "阅读": ("阅读", "读书", "看书", "课外书"),
    "写作": ("论文", "写作", "写报告", "写文章"),
    "编程": ("编程", "代码", "算法", "刷题", "python", "java", "程序设计"),
    "专注": ("专注", "番茄", "注意力", "集中精力", "深度工作", "分心", "效率", "休息"),
    "作息": ("作息", "起床", "早起", "睡觉", "睡眠", "入睡", "熬夜", "午休", "午睡", "洗澡"),
    "用餐": ("吃饭", "用餐", "早餐", "早饭", "午餐", "午饭", "晚餐", "晚饭", "做饭"),
    "运动": ("运动", "健身", "锻炼", "跑步", "游泳", "瑜伽", "打球", "骑行", "晨跑", "夜跑"),
    "出行": ("通勤", "出行", "坐车", "地铁", "路上", "路程", "公交"),
    "工作": ("工作", "上班", "下班", "会议", "开会", "实习", "加班"),
    "生活": ("生活", "家务", "家人", "陪伴", "带娃", "打扫", "购物", "娱乐", "社交"),
    "早间": ("早晨", "清晨", "早上", "上午", "早间", "早读", "晨读"),
    "午间": ("中午", "午间", "午后", "下午"),
    "晚间": ("晚上", "晚间", "夜间", "夜里", "傍晚", "晚自习"),
    "周末": ("周末", "周六", "周日", "星期六", "星期天", "双休"),
}
STUDY = {"数学", "外语", "阅读", "写作", "编程"}
LIFE = {"作息", "用餐", "运动", "出行"}
SCHEDULE = re.compile(r"安排|规划|计划|排程|排课|日程|时间表|时间段|什么时候|几点|时段|复盘")
EXPLICIT = re.compile(
    r"^(?:请你?|麻烦你?)?(?:帮我|给我|替我)?(?:长期)?"
    r"(?:记住|记下|记一下|记录一下|记到长期记忆|记入长期记忆|记着)"
    r"(?:这[一点件事]{1,3})?[\s，,：:]*"
)
OPT_OUT = re.compile(
    r"(?:不用|不必|不需要|不要|不想|禁止|别|无需|先不).{0,8}(?:记住|记下|记录|记忆|保存|存入|记了)"
    r"|只[在限].{0,5}(?:这次|本次|这轮|当前对话)|忘掉|忘记|删除.{0,5}记忆"
)
PRIVATE = re.compile(
    r"密码|验证码|身份证号|银行卡号|私钥|密钥|口令|api[ _-]?key|password|token\b", re.I
)
CONSTRAINT = re.compile(
    r"不能|不可以|不要安排|别安排|不安排|必须|固定|不占用|不可|最晚|不超过|只在"
)
GOAL = re.compile(r"目标|计划在|打算|力争|考上|通过.{0,10}考试|想要?在.{0,16}(学完|完成|掌握)")
PREFERENCE = re.compile(r"喜欢|习惯|偏好|倾向|适合|更想|擅长|效率|通常|一般|更容易")
COMMON = {
    "帮我",
    "请帮",
    "今天",
    "明天",
    "安排",
    "计划",
    "一下",
    "我的",
    "一个",
    "怎么",
    "什么",
    "时候",
    "时间",
    "可以",
    "需要",
    "任务",
    "进行",
    "每天",
    "比较",
    "记住",
}


def topic_tags(text: str) -> list[str]:
    text = normalized_text(text)
    tags = [tag for tag, words in TOPICS.items() if any(word in text for word in words)]
    if STUDY.intersection(tags) and "学习" not in tags:
        tags.append("学习")
    if LIFE.intersection(tags) and "生活" not in tags:
        tags.append("生活")
    return tags


def explicit_memories(content: str) -> list[MemoryFields]:
    """Only a direct instruction can confirm verbatim text without an AI proposal."""
    text = content.strip()
    match = EXPLICIT.match(text)
    if not match or OPT_OUT.search(text) or PRIVATE.search(text) or re.search(r"[?？]", text):
        return []
    body = text[match.end() :].strip()
    if re.search(r"^(?:了吗|了什么|什么|哪些|我说过|没有|没$)|[吗么呢]$", body):
        return []
    if re.search(r"改为|更正|改成|不再|更新.{0,6}(?:习惯|偏好|记忆)|以前.{0,16}现在", body):
        return []
    if not 2 <= len(body) <= 2000 or body in {"了吗", "了没", "上面", "这个", "这些", "这条"}:
        return []
    records = []
    for part in re.split(r"[；;\n。]+", body):
        fact = EXPLICIT.sub("", part).strip(" ，,：:！!")
        fact = re.split(r"[，,]\s*(?:然后|再|顺便)?(?:请|帮我|提醒我|给我)", fact)[0]
        if re.match(r"^(?:然后|再|顺便|另外)?(?:请|帮我|给我|提醒我|安排|创建|生成)", fact):
            break
        if len(fact) < 2:
            continue
        tags = topic_tags(fact)
        if CONSTRAINT.search(fact):
            kind = "constraint"
        elif GOAL.search(fact):
            kind = "goal"
        elif PREFERENCE.search(fact):
            kind = "preference"
        else:
            kind = "context"
        records.append(MemoryFields(kind=kind, title=fact[:48], content=fact, tags=tags[:10]))
    return records if len(records) <= 5 else []


def memory_key(text: str) -> str:
    return re.sub(r"\s+", "", normalized_text(text)).strip("。.!！,，;；")


def query_terms(query: str) -> list[str]:
    """Use intact Latin terms and Chinese bigrams, excluding common scheduling filler."""
    terms = []
    for word in re.findall(r"[a-z][a-z0-9_+#.-]+|[\u3400-\u9fff]{2,}", normalized_text(query)):
        if word[0].isascii():
            terms.append(word[:40])
        else:
            terms.extend(word[i : i + 2] for i in range(len(word) - 1))
    return list(dict.fromkeys(term for term in terms if term not in COMMON))[:32]


def planning_query(instruction: str | None, tasks: Iterable[dict]) -> str:
    titles = " ".join(str(task.get("title") or "")[:60] for task in tasks)
    return f"{(instruction or '')[:500]} {titles[:1500]} 规划"


def recall_score(
    query: str, terms: set[str], topics: set[str], item: dict, *, search: bool = False
) -> int:
    title = normalized_text(item["title"])
    content = normalized_text(item["content"])
    tags = {normalized_text(tag) for tag in item["tags"]}
    text = f"{title} {content} {' '.join(tags)}"
    score = 0
    if query and query in text:
        score += 120 if query in tags or query == title else 80
    score += sum(
        18 if term in tags else 9 if term in title else 5 if term in text else 0 for term in terms
    )
    overlap = topics.intersection(topic_tags(text))
    score += sum(6 if tag in {"学习", "生活"} else 16 for tag in overlap)
    if not search:
        scheduling = bool(SCHEDULE.search(query))
        if scheduling and "学习" in topics and "专注" in topic_tags(text):
            score += 9
        if item["kind"] == "constraint" and (scheduling or topics):
            score += 15
        elif score or (scheduling and not topics):
            score += {"goal": 5, "preference": 4}.get(item["kind"], 0)
        if any(cue in query for cue in ("记得我", "我的记忆", "我的偏好", "我的习惯", "了解我")):
            score += 2
    return score
