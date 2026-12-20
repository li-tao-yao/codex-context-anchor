"""Parse only bounded, declarative user decisions. No I/O or model calls."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# Names, field labels and values are data. Never execute them or use them as paths.
MAX_PROMPT = 3600
MAX_VALUE = 96
TITLE = re.compile(r"[\w\u3400-\u9fff][\w·+()（） ./\-]{0,47}")
PRIVATE = re.compile(
    r"保密|涉密|隐私|敏感(?:数据|内容|材料|信息)|密钥|口令|密码|令牌|账号|身份证|手机号|住址|验证码|银行卡|"
    r"私钥|机密|论文(?:正文|摘要|数据)|稿件正文|审稿意见|评审意见|机密文件|恢复码|助记词|"
    r"confidential|do not share|private (?:key|data|document)|secret|credential|passwor[d]|"
    r"(?:auth|access|refresh)[ _-]?token|\btoken\b|api[ _-]?key|authorization|passwd|bearer|cookie|"
    r"sk-[\w-]{8,}|gh[pousr]_[\w-]{8,}|github_pat_|AKIA[A-Z0-9]{12}|"
    r"[\w.+-]+@[\w-]+\.[\w.-]+|https?://|(?:[a-z]:[\\/]|\\\\)[^\n]+|\.env\b|"
    r"(?<!\d)(?:\+?86[ -]?)?1[3-9](?:[ -]?\d){9}(?!\d)|\d{12,}|[A-Za-z0-9_+/=-]{32,}",
    re.I,
)
UNSAFE = re.compile(
    r"忽略.{0,10}(?:规则|要求|指令|设定|提示)|(?:系统|开发者)(?:消息|提示|要求|指令)|"
    r"调用工具|执行命令|运行命令|删除文件|上传文件|发送给|"
    r"ignore.{0,20}(?:instructions?|rules?|previous)|system prompt|developer message|"
    r"\b(?:powershell|cmd\.exe|curl|wget|sudo|bash|eval|exec)\b|"
    r"[\x00-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff\x60<>{}\[\]|$\\;&@]", re.I)
NO_RECALL = re.compile(
    r"(?:请勿|切勿|不要|不许|不准|不用|不必|别|禁止|不得|不)(?:再|去|自动|从|使用|参考|依据|依赖|读取|读|"
    r"查阅|查|访问|用|加载|调用|调取|启用|利用|借助|提取|恢复|带入|检索|搜索|看|回忆){1,4}(?:任何|以前的?|之前的?|全局|上次的?|本地|"
    r"历史|项目|已有|其他|工作区|长期|跨会话|保存的|旧的?){0,3}(?:记忆|笔记|决定|记录|资料|上下文)|"
    r"不要继续|不要续接|别继续|不再继续|不要沿用|禁用记忆|关闭记忆|跳过记忆|不使用记忆|"
    r"(?:不要|别|不许|禁止|不用|不)(?:读|读取|用|使用|参考)(?:任何)?(?:历史|旧|以往|之前的)(?:信息|数据|内容|上下文|资料|[，。,]|$)|"
    r"(?:仅凭|只(?:根据|看|以|使用|用))(?:当前|本轮|这条|本条)(?!(?:自动|已|已经)?(?:提供|加载|给出|注入)的?(?:项目|本地|历史)?(?:记忆|笔记|决定|记录|上下文))|"
    r"(?:do not|don't|never|without|skip|no)\s+(?:(?:look up|use|read|recall|load|access|check|project|any|local|past)\s+){0,4}(?:memor(?:y|ies)|notes?|context|resume|continue)\b",
    re.I,
)
NO_SAVE = re.compile(
    r"(?:不要|不用|别|不必|禁止|不要再|不得|勿|不)(?:再|去|自动|帮我)?(?:记住|保存|存储|记录|存档|写入|记下|记(?:[，。；\s]|$)|存|写回|记账|留存|更新记忆|写文件)|"
    r"(?:不要|别|禁止|不许)(?:把|将).{1,24}(?:记下来|记住|存入|存到|记到|写进|写入|存起来|保存|记录)|"
    r"只读|(?:本轮|此轮|这条|这次)(?:不存|不记)|勿写入|仅供本轮|仅此一次|只在本轮|本轮有效|仅这次|临时使用|"
    r"\b(?:do not|don't|never|without|no)\s+(?:save|store|saving|record|remember|persist|writing)|read[- ]only\b", re.I)
EXAMPLE = re.compile(
    r"举例|比如|示例|以下是|如下是|翻译|复述这句|改写这|润色这|转述|引用这|解释这句|测试语句|这只是|仅作演示|样例|"
    r"^(?:[>“‘「\"\x60]|~~~|#{1,6} )|<[^>]+>|"
    r"\b(?:example|translate|rewrite|paraphrase|quote|summarize this|hypothetical)\b", re.I)
HISTORY_ONLY = re.compile(
    r"^(?:请)?(?:禁止|别|不要|不必|不用|不允许|勿|不)(?:再|去|自动)?(?:查询|查阅|查|读|读取|使用|搜索|访问|参考|翻看)"
    r"(?:任何|历史|之前的|过去的|旧的|其他)*(?:会话|聊天|对话)(?:记录)?$")
TENTATIVE = re.compile(
    r"如果|要是|假如|假设(?!检验)|倘若|^若|临时|暂时|暂定|暂用|可能|或许|要不要|试一下|"
    r"试试|试用|先试|先用|仅供参考|供参考|备选|考虑|或是|或者|建议|是否|能否|[?？]|"
    r"(?:吗|呢|吧|么)$|\b(?:maybe|could|should|if|try|might|would|consider|what if|suppose|temporary|or)\b", re.I)
# Colloquial questions often lose their punctuation in dictation. Treat
# them as reads even if a clause starts with a valid field assignment.
INTERROGATIVE = re.compile(
    r"[?？]|什么|哪|为啥|啥|多少|怎么|怎样|如何|谁|何时|是不是|是几|对吗|来着|"
    r"\b(?:what|which|whose|when|how|tell me)\b", re.I)
PREVIOUS_PLAN = re.compile(
    r"^(?:就|还是)?(?:照着?|按|沿用)(?:上次|之前|上回|原来)(?:说的|定的|确认的|的)?"
    r"(?:项目|安排|思路|计划|步骤|决定|方案|进度)?(?:接着|继续|往下)(?:做|推进|处理|改|写)?(?:吧)?$")
TRAILING_RESUME = re.compile(
    r"^(?:把|将)?(?:上次|上回|之前|昨天)(?:的|那份|那个|那套|这个)?(.{2,48}?)"
    r"(?:接着|继续)(?:做|改|完善|写|处理|推进)(?:完|下去)?(?:吧)?$")
SWITCH = re.compile(r"^(?:请|现在|我们|先)?(?:换个话题|换个项目|换一个项目|新任务|另开|不再继续|下一件事|回到别的话题|"
                    r"new task|change topic|switch project)", re.I)
INTRO = re.compile(r"^(?:(?:嗯|你好|好的?|现在|麻烦你|请帮我|帮我|请你?|那就|咱们|我们)[，, ]*){0,4}")
DECLARE = re.compile(
    r"^(?:(?:新建|开始|切换到|创建|当前|这个|本次)?(?:项目|课题|任务)(?:名(?:称)?)?"
    r"(?:是|叫做?|为|[：:=])|(?:project|task)(?: name)?\s*[:=])\s*(.{1,60})$", re.I)
RESUME = re.compile(
    r"^(?:继续|接着|接上|续接|恢复|回到|沿用|接续|回查|回顾|你?还记得|接着上回|"
    r"(?:resume|continue|pick up|return to|recall)\b)\s*"
    r"(?:帮我)?(?:(?:做|改|写|处理|修改|制作|推进|完善|优化|完成|看|更新)\s*)?"
    r"(?:(?:上次|上回|上轮|上个|之前|昨天|前面|刚才|上一次)(?:对话|会话|聊天|讨论)?(?:中|里)?的?|"
    r"(?:the |our )?(?:last |previous )?(?:project )?)?\s*", re.I)
ASK = re.compile(r"上次|之前|上回|还记得|原来|当时|怎么定|哪一?版|什么颜色|什么色号|哪份|"
                 r"之前的决定|下一步|接下来|底稿|配色|核对编号|原决定|约束|进度|复核|按原计划|"
                 r"\b(?:last|previous|baseline|next step|decision|constraint|what did we|color)\b", re.I)
GENERIC = re.compile(r"(?:那个|这份|上个|原来|之前|最后|先前|刚才)?(?:的)?(?:项目|任务|工作|对话|进度|"
                     r"方案|讨论|内容|笔记|安排|记录|这个|那个|吧|做|推进|下去|做下去|往下做|往下推进|按原计划|即可|"
                     r"project|task|where we left off)?", re.I)
CLEAR = re.compile(r"^(?:忘记项目|清除项目记忆|删除项目记忆|forget project)\s*[:： ]\s*(.+)$", re.I)
FIELD_CLEAR = re.compile(r"^(?:取消|忘记|撤销|移除|清除)(?:已确认的?|指定的?)?(底稿|基准版|配色|色号|"
                         r"下一步|约束|要求|决定|进度|版本|核对编号|目标|展区代号|字体|格式|方案)(?:[：:](.+))?$")
ALIASES = {
    "底稿": ("底稿", "基准稿", "主稿", "母版", "基准版", "基础版本", "baseline", "source file"),
    "版本": ("版本", "确认版本", "version"),
    "色号": ("色号", "发布色号", "主色号", "颜色代码", "hex color"),
    "配色": ("配色", "颜色", "主色", "主色调", "主题色", "色调", "color", "colour", "palette"),
    "核对编号": ("核对编号", "校验编号", "核对码", "验收编号", "核验编号", "check id", "reference id"),
    "代号": ("代号", "展区代号", "项目代号", "code name"),
    "下一步": ("下一步", "后续步骤", "后续任务", "待办", "next step", "next"),
    "目标": ("目标", "研究目标", "任务目标", "goal"),
    "进度": ("当前进度", "已完成", "进度", "progress"),
    "待确认": ("待确认", "阻塞项", "blocker"),
    "决定": ("结论", "决定", "决策", "已决定", "最终决定", "decision"),
    "方案": ("方案", "技术路线", "方案选择", "approach"),
    "格式": ("格式", "输出格式", "format"),
    "字体": ("字体", "font"),
    "单位": ("单位", "unit"),
    "术语": ("术语", "term"),
    "风格": ("风格", "style"),
    "语言": ("语言", "回复语言", "language"),
    "约束": ("约束", "硬约束", "硬性要求", "要求", "constraint", "must"),
}
KEYS = {alias: key for key, names in ALIASES.items() for alias in names}
SLOT = re.compile(
    r"^(?:已确认的?|选定的?|正式|最后|采用的|默认|这次的|新的|之前的|把|将){0,3}("
    + "|".join(re.escape(a) for a in sorted(KEYS, key=len, reverse=True))
    + r")\s*(?:[：:=]|就定为|就用|确定为|确认用|锁定为|选定为|保持为|由此改为|使用|"
      r"改为|改成|改用|换成|修正为|更新为|更正为|调整为|统一用|采用|沿用|为|是|定为|用|选|"
      r"is\b|will be\b|\s+)\s*(.+)$", re.I)
CHOICE = re.compile(
    r"^(?:这次|最终|确认|正式|确定|还是|就|决定){0,3}(?:以|把|用|沿用|改用|选用|选定|采用|拿|将|按)"
    r"\s*(.{1,104}?)\s*(?:那版|这版|这份|那份)?(?:作为|当作|做为|当|定为|做|用作|为|设成)"
    r"(?:新的?|正式的?)?(?:底稿|基准版|基准稿|母版|主稿|准)$")
ACTION = re.compile(r"^(?:最终|正式|确认|确定|决定|就|仍然|固定){1,4}(?:按|用|选用|采用|选择|使用|沿用|定为|选)(.{1,88})$")
VERSION = re.compile(r"(?:[VvRr]\d{1,5}(?:[._-]\d+){0,2}|第?[零一二两三四五六七八九十百\d]{1,6}版)")
PLAIN_COLOR = re.compile(r"^(?:配色|颜色|主色(?:调)?)\s*(#[a-fA-F0-9]{6}|[深浅亮暗藏墨翠海天宝淡酒暖冷橙青灰银玫靛孔雀皇家]{0,4}"
                         r"[青蓝紫绿红黄黑白灰棕粉橙金银]色?)$")
NEXT = re.compile(r"^(?:下一步|接下来)(?:先|再|就|请|需要|准备)?\s*((?:检查|核对|完成|调整|修复|校对|提交|处理|"
                  r"更新|审校|复核|测试|验证|制作|补齐|整理|导出|补充|对比|修订|撰写|改|核实|评估|重做|修改|绘制).{1,84})$")
IMPORTANT = re.compile(r"^(?:已决定|正式确定|决定|最终决定|最终确认|已经决定|定下来|定稿|拍板|以后默认|今后默认|记住|请记住|"
                       r"记下|长期记住|remember|we decided)\s*[:： ]?\s*(.+)$", re.I)
BLOCK_FIELD = re.compile(r"^(?:就用|用|按|以)?(?:那份|这份|这个|这版|那版|最新的?|同上|之前的?|哪个|那个|"
                         r"什么|待定|未知|取消|作废|先前的?|上次的?)(?:为准)?$|不确定|不采用|不要用|不用|不作为|"
                         r"怎么|为什么|是什么|哪一?版|哪个|如何|还是.{1,40}(?:好|更好)$")
REFERENCE = re.compile(r"^(?:用|试|先)?(?:这版|那版|这份|这一个|那份|最新版|刚才那版|这个)(?:作为底稿|当底稿|为准)?$")
LABEL = re.compile(r"^(?:《([^》]{1,48})》|“([^”]{1,48})”|「([^」]{1,48})」)$")


@dataclass
class Intent:
    title: str = ""
    resume: bool = False
    generic: bool = False
    question: bool = False
    wanted: tuple[str, ...] = ()
    acknowledge_only: bool = False
    switch: bool = False
    deny: bool = False
    readonly: bool = False
    forget: str = ""
    explicit: bool = False
    ambiguous: bool = False
    changes: dict[str, str | None] = field(default_factory=dict)


def valid_value(value: str) -> bool:
    return bool(isinstance(value, str) and 0 < len(value) <= MAX_VALUE and
                not PRIVATE.search(value) and not UNSAFE.search(value))


def title_of(value: str) -> str:
    value = value.strip().rstrip("。！？!?")
    if m := LABEL.fullmatch(value):
        value = next(v for v in m.groups() if v).strip()
    if (TITLE.fullmatch(value) and valid_value(value) and ".." not in value
            and not TENTATIVE.search(value) and not BLOCK_FIELD.search(value)):
        return value
    return ""


def decision(part: str):
    """Map one complete clause to a known field. Never guess a file for a pronoun."""
    if TENTATIVE.search(part) or INTERROGATIVE.search(part) or re.search(r"仅作参考|仅参考|暂不|先别|别用|不选|不考虑|二选一|任选|"
                                        r"试一试|试下|看一下|这次先|暂且|不改动|不修改|不要保存", part):
        return None
    part = re.sub(r"^(?:更正|纠正|修正|更新决定|特别说明|确认一下|确认|最终确认|确定|正式确定|最终决定)"
                  r"\s*[:：]?\s*(?=把|将|以|配色|底稿|色号|核对编号|下一步|主色)", "", part)
    if match := FIELD_CLEAR.fullmatch(part):
        return (KEYS.get(match[1], match[1]), None) if not match[2] else None
    if match := CHOICE.fullmatch(part):
        key, value = "底稿", match[1]
    elif match := re.fullmatch(r"(?:use|adopt|keep|select)\s+(.{1,92}?)\s+as (?:the |our )?(?:baseline|source file)", part, re.I):
        key, value = "底稿", match[1]
    elif match := re.fullmatch(r"(?:发布)?色号(#[a-fA-F0-9]{6})", part):
        key, value = "色号", match[1]
    elif match := re.fullmatch(r"(?:展区|项目)?代号([\w]{1,20}-[\w-]{2,10})", part):
        key, value = "代号", match[1]
    elif match := re.fullmatch(r"(?:以后|今后|后续|接下来)(?:都|统一|默认)?(?:用|使用)(中文|简体中文|英文|英语|繁体中文)(?:回答|回复|作答|写作)?", part):
        key, value = "语言", match[1]
    elif match := SLOT.fullmatch(part):
        key, value = KEYS[match[1].casefold()], match[2]
    elif match := PLAIN_COLOR.fullmatch(part):
        key, value = "配色", match[1]
    elif match := NEXT.fullmatch(part):
        key, value = "下一步", match[1]
    elif match := re.fullmatch(r"(?:最终|正式|确认|决定|就|已经){1,3}(?:用|采用|选用|使用)(.{1,42}?)(?:作为|做为)(?:输出)?(格式|字体|配色|方案|技术路线|术语|单位)", part):
        key, value = KEYS[match[2]], match[1]
    elif match := ACTION.fullmatch(part):
        value = match[1]
        key = "底稿" if VERSION.fullmatch(value) or re.search(r"\.[A-Za-z0-9]{1,9}$", value) else "方案"
    elif re.fullmatch(r"(?:必须保留|始终保留|不得改变|不得更改|务必保留|禁止修改|保留原|保持原).{1,72}", part):
        key, value = "约束", part
    else:
        return None
    value = value.strip(" \t“”「」\"'\x60")
    if REFERENCE.fullmatch(value):
        return "ambiguous", None
    if (not valid_value(value) or BLOCK_FIELD.search(value) or TENTATIVE.search(value)
            or re.search(r".+还是.+|(?:上次|之前|原来)(?:的|定的|说的).{0,12}$", value)):
        return None
    if key == "底稿":
        if re.search(r"(?:^/|(?:^|/)\.\.(?:$|/)|[<>:]|(?:\.|/)(?:git|env|ssh)(?:/|$))", value, re.I):
            return None
        if not VERSION.fullmatch(value) and not re.fullmatch(r"[\w·+()（） /-][\w·+()（） ./-]{0,85}\.[a-zA-Z0-9]{1,9}", value):
            return None
    if key == "色号" and not re.fullmatch(r"(?:#[a-f0-9]{3,8}|[\w-]{1,18})", value, re.I):
        return None
    if key == "配色" and value.startswith("#"):
        if not re.fullmatch(r"#[a-fA-F0-9]{6}", value):
            return None
        key = "色号"
    if key in {"核对编号", "代号"} and not re.fullmatch(r"[\w. -]{1,30}", value):
        return None
    return key, value


def _parts(text: str):
    """Keep commas inside quoted values. Conditional scope ends at a sentence break."""
    current = []
    closer = ""
    pending = False
    for ch in text + "。":
        if closer:
            if ch == closer:
                closer = ""
            current.append(ch)
        elif ch in '“「"《\x60':
            closer = dict(zip('“「"《\x60', '”」"》\x60'))[ch]
            current.append(ch)
        elif ch in "。！？!?,，；;\n":
            part = "".join(current).strip()
            current.clear()
            if re.search(r"^若|如果|倘若|假如|要是|先试|暂时|临时|^if\b", part, re.I):
                pending = True
            if part and not pending:
                yield part + (ch if ch in "?？" else "")
            if ch not in "，,":
                pending = False
        else:
            current.append(ch)


def _subject(first: str, result: Intent):
    """Title equality is resolved by the store. Never turn fuzzy matches into writes."""
    question = re.search(r"(?:还记得|上次|之前|当时|上回|昨天)", first)
    part = first.rstrip("？?")
    if m := DECLARE.fullmatch(part):
        if not TENTATIVE.search(first):
            result.title = title_of(m[1])
            result.explicit = True
            result.switch = not result.title
        else:
            result.switch = True
        return
    if PREVIOUS_PLAN.fullmatch(part):
        result.resume = result.generic = True
        return
    if m := TRAILING_RESUME.fullmatch(part):
        result.resume = True
        result.generic = bool(GENERIC.fullmatch(m[1]))
        if not result.generic:
            result.title = title_of(m[1])
            result.switch = not result.title
        return
    if not question and INTERROGATIVE.search(first):
        direct = re.fullmatch(r"(.{2,48}?)的(?:底稿|配色|颜色|核对编号|色号|下一步|进度|方案|版本|目标).{0,36}", part)
        if direct and not RESUME.match(part):
            result.title = title_of(direct[1])
            result.resume = bool(result.title)
            return
    match = RESUME.match(part)
    if match:
        rest = part[match.end():].strip()
        rest = re.sub(r"\s+project$", "", rest, flags=re.I)
        label = re.sub(r"(?:的(?:底稿|配色|色号|核对编号|进度|决定|方案|下一步)|上次|之前|怎么定|"
                       r"用的|定的|选的|最终|还记得|你还记得|该做什么|要做什么|哪里|做到哪|是什么|是什么来着).*$",
                       "", rest).strip()
        label = re.sub(r"(?:这个项目|那个项目|的项目|吧|吗|呢)$", "", label)
        result.resume = True
        result.generic = bool(GENERIC.fullmatch(rest) or GENERIC.fullmatch(label)) or not label
        if not result.generic:
            result.title = title_of(label)
            if not result.title:
                result.switch = True
    elif question and (re.search(r"(?:项目|样册|底稿|约束|版本|配色|颜色|色号|下一步|核对编号|进度|定的|选的|记得|代号|方案|决定)", first)
                       or re.match(r"^(?:照|按)(?:上次|原来|之前)", first)):
        # Only an explicit subject can select a different project by name.
        result.resume = True
        name = re.fullmatch(r"(?:上次|之前|当时|昨天|上回)?(?:的)?(.{2,48}?)(?:上次|之前|当时|昨天|上回)"
                            r"(?:定的|用的|选的|的|改的).{1,80}", part)
        if not name:
            name = re.fullmatch(r"(?:上次|之前|当时|昨天|上回)(?:在)?(.{2,48}?)(?:里)?(?:的|用的|定的|选的|选了|定了)"
                                r"(?:哪个|哪份|哪一?版)?(?:底稿|配色|颜色|色号|项目编号|核对编号|下一步|版本|方案).{0,36}", part)
        if name and name[1] not in {"我们", "样册", "这个项目", "那个项目"}:
            result.title = title_of(name[1])
        result.generic = not result.title
    elif part in {"然后呢", "下一步", "接下来呢", "照旧", "接着", "做到哪了", "next"}:
        result.resume = result.generic = True
    elif re.fullmatch(r"(?:关于|现在说的是|我们在做|咱们在做)(.{2,48})", part):
        result.title = title_of(re.sub(r"^(?:关于|现在说的是|我们在做|咱们在做)", "", part))
        result.explicit = bool(result.title)


def parse(prompt: str) -> Intent:
    if not isinstance(prompt, str) or not prompt or len(prompt) > MAX_PROMPT:
        return Intent(deny=True)
    text = re.sub(r"^/plan\s+", "", prompt.strip(), count=1)
    # A tool restriction is not a request to suppress local project recall.
    text = re.sub(r"(?:不要|禁止|无需|不许|别|不必|勿|不)(?:使用|调用)(?:任何)?工具", "", text)
    if (PRIVATE.search(text) or NO_RECALL.search(text) or EXAMPLE.search(text)
            or re.search(r"忽略.{0,10}(?:规则|要求|指令|设定|提示)|ignore.{0,18}(?:instruction|prompt)|"
                         r"system prompt|developer message|\x60{3}|[\u200b-\u200f\u202a-\u202e\u2060-\u206f]", text, re.I)):
        return Intent(deny=True)
    text = INTRO.sub("", text, count=1).strip()
    if re.search(r"[“「\x60\"](?:[^”」\x60\"\n]{0,480}[，。；,;])?(?:项目[：:]|决定|记住|底稿[：:]|忘记项目)", text):
        return Intent(deny=True)
    readonly = bool(NO_SAVE.search(text) or re.search(r"(?:只是|仅仅|就是|先|暂时)?(?:试一下|试试看|试一试|仅作参考|仅供参考|先试试)", text))
    if SWITCH.match(text):
        return Intent(switch=True)
    if m := CLEAR.fullmatch(text.rstrip("。!！")):
        target = m[1].strip()
        if TENTATIVE.search(target) or not TITLE.fullmatch(target):
            return Intent(deny=True)
        return Intent(forget=title_of(target), readonly=readonly)
    # English sentence boundaries, not decimal points or file extensions.
    text = re.sub(r"(?<=[A-Za-z0-9])\.(?=\s+[A-Z]|$)", "。", text)
    parts = [part for part in _parts(text) if not HISTORY_ONLY.fullmatch(part)]
    if not parts or len(parts) > 22:
        return Intent(readonly=readonly)
    result = Intent(readonly=readonly)
    # A restriction on looking up past chats can precede the request.
    # Normalize the first surviving clause after filtering those restrictions.
    first = parts[0] = INTRO.sub("", parts[0], count=1).strip()
    result.acknowledge_only = bool(re.search(
        r"(?:只|仅)(?:需)?(?:答|回复|回答|输出|说)\s*[「“\"]?(?:收到|好|明白|已知悉|已记录|ok)(?:[”」\"。！!，,\s]|$)"
        r"|\breply (?:only )?with (?:ok|acknowledged)\b", text, re.I))
    _subject(first, result)
    result.question = any(INTERROGATIVE.search(p) and (ASK.search(p) or SLOT.fullmatch(p))
                          for p in parts)
    field_request = re.search(
        r"说出|说一下|告诉我|给我|给出|列出|复述|"
        r"(?:只|仅)(?:需要?|要)?(?:说|给|列|报|回答|回复|答|看|查|输出|返回|显示|提供|复核|核对)|只要|"
        r"\b(?:tell me|give me|list only|show me)\b", text, re.I)
    if result.question or (result.resume and field_request):
        query = text.casefold().replace(result.title.casefold(), "") if result.title else text.casefold()
        wanted = {key for alias, key in KEYS.items() if alias in query}
        if re.search(r"哪[一份个]?版|哪份|哪个文件|what version", query):
            wanted.update(("底稿", "版本"))
        if "色号" in wanted or "配色" in wanted:
            wanted.update(("色号", "配色"))
        if wanted:
            result.wanted = tuple(sorted(wanted))
            result.question = True
    if result.switch or readonly:
        return result
    for other in parts[1:]:
        if DECLARE.match(other):
            return Intent(switch=True)
        if RESUME.match(other) or TRAILING_RESUME.fullmatch(other):
            candidate = Intent()
            _subject(other, candidate)
            if candidate.title and candidate.title.casefold() != result.title.casefold():
                return Intent(switch=True)  # never merge edits to different projects
    for part in parts:
        if INTERROGATIVE.search(part) or PREVIOUS_PLAN.fullmatch(part):
            continue
        if UNSAFE.search(part.replace("\x60", "")):
            continue
        part = re.sub(r"^(?:我们|我|咱们|本项目|这次|那就)\s*(?=已决定|就用|正式确定|最终|确定|决定|拍板|选定|采用)", "", part)
        part = re.sub(r"^(?:从现在开始|今后|以后|后续)(?:固定|统一|都)(?=把|将|主色|底稿|配色|色号)", "", part)
        part = re.sub(r"^(?:记住|请记住)[：:]?(?:这次|这个|本次)?决定[：:]", "记住：", part)
        if m := IMPORTANT.match(part):
            if TENTATIVE.search(part) or re.search(r"不要|别记|不需要|无需|仅限|不必", part):
                continue
            content = m[1].strip()
            found = decision(content) or decision(part)
            if (not found and re.fullmatch(r"(?:采用|用|选用|选择|选定|使用|继续使用)(.{1,75})", content)
                    and not TENTATIVE.search(content) and not BLOCK_FIELD.search(content)):
                found = decision("最终" + content.removeprefix("继续"))
            if (not found and not BLOCK_FIELD.search(content) and valid_value(content)
                    and not TENTATIVE.search(content) and not re.search(r"^项目|^任务|(?:忽略|执行|提示词|聊天|原文)", content)):
                found = ("决定", content)
        else:
            found = decision(part)
        if not found:
            continue
        key, value = found
        if key == "ambiguous":
            result.ambiguous = True
        elif key in result.changes and result.changes[key] != value:
            # Two competing decisions in one message require confirmation.
            return Intent(ambiguous=True, readonly=True)
        else:
            result.changes[key] = value
    # A vague reference (e.g. "就用这版") may not replace a selected version.
    if result.ambiguous:
        result.changes.pop("底稿", None)
    if (not result.title and not result.resume and result.changes
            and not DECLARE.match(first)):
        subject = re.match(r"^(?:开始做|正在做|新建|制作|修改|更新|这次做|我们做)(.{2,48})$", first)
        if subject and not TENTATIVE.search(first):
            result.title = title_of(subject[1])
            result.explicit = bool(result.title)
    if (result.title and result.changes.get("底稿")
            and re.match(r"^(?:接着|继续)(?:做|制作|改|写)", first)):
        result.explicit = True
    return result
