"""Apply the same user-facing language policy to main and specialist agents."""

from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import SystemMessage


class ResponseLanguageMiddleware(AgentMiddleware):
    def before_model(self, state, runtime):
        return {'messages': [SystemMessage(
            id='runtime-response-language',
            content=(
                '【对用户的回复语言】默认使用简体中文。此要求覆盖每一条对用户可见的消息：'
                '开始处理时的进度说明、中途说明、补充信息问题、审批说明、最终结论和报告。'
                '即使工具说明、框架说明或检索材料是英文，也请用中文向用户说明。'
                '例如：“正在查询物料和采购价格”“正在生成价格对比图”。'
                '进度说明只需简短描述业务动作，不展示内部推导、技能目录或调用细节。'
                '品牌、型号、代码、字段名、网址可保留原文。'
                '只有用户明确要求其他语言时才按其要求切换。'
            ),
        )]}

    async def abefore_model(self, state, runtime):
        return self.before_model(state, runtime)
