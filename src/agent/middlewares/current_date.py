"""Supply a fresh server date and calendar-derived relative dates to every model."""

import json
from datetime import datetime, timedelta, timezone

from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import SystemMessage


BEIJING = timezone(timedelta(hours=8), name='Asia/Shanghai')


def relative_dates(now: datetime | None = None) -> dict[str, str]:
    """Resolve day/week offsets in Beijing time, independent of host timezone."""
    instant = now if now is not None else datetime.now(timezone.utc)
    if instant.tzinfo is None:
        raise ValueError('The reference time must include a timezone')
    today = instant.astimezone(BEIJING).date()
    dates = {
        label: (today + timedelta(days=offset)).isoformat()
        for label, offset in [('今天', 0), ('明天', 1), ('后天', 2)]
    }
    monday = today - timedelta(days=today.weekday())
    for prefix, week_offset in [('本周', 0), ('下周', 7), ('下下周', 14)]:
        for weekday, name in enumerate('一二三四五六日'):
            dates[prefix + name] = (monday + timedelta(days=week_offset + weekday)).isoformat()
    return dates


class CurrentDateMiddleware(AgentMiddleware):
    """Refresh one authoritative date message before each model invocation."""

    def before_model(self, state, runtime):
        dates = relative_dates()
        content = (
            '【当前日期：服务器时钟】\n'
            f'时区：Asia/Shanghai（北京时间，UTC+8）。今天是 {dates["今天"]}。\n'
            '相对日期对照（由程序按日历计算）：\n'
            + json.dumps(dates, ensure_ascii=False)
            + '\n处理订单日期时必须使用上述当前日期和对照表。周一是一周的起点，'
            '“下周五”取下一日历周的星期五，不是距离今天最近的星期五。'
            '“周”“星期”“礼拜”表示同一星期规则，“周天”按“周日”处理。'
            '\n历史业务记录的 createTime、updateTime、orderTime、网页日期以及旧对话中的'
            '“今天”都不能代替服务器当前日期。不要从采购记录推断今天。'
            '\n用户已明确给出的绝对日期应保留；未给年份或含糊的日期无法确定时先询问。'
            '委派时保留用户原本的日期表述，并附上按本表解析的绝对日期。'
            '审批时展示 yyyy-MM-dd 格式的交货日期。'
        )
        return {'messages': [SystemMessage(content=content, id='runtime-current-date')]}

    async def abefore_model(self, state, runtime):
        return self.before_model(state, runtime)
