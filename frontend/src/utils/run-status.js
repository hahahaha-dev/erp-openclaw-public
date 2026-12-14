const toolLabels = {
  part_query: '查询物料', part_search: '查询物料',
  inventory_query: '查询库存', inventory_warning: '核对库存预警',
  supplier_get: '查询供应商', supplier_query: '查询供应商',
  order_get: '查询订单', order_search_details: '查询采购历史',
  generate_visualization: '生成图表', task: '准备业务查询',
  read_file: '读取任务所需资料', write_file: '保存处理结果', execute: '执行数据处理'
}

export function runStatus(messages, streaming) {
  if (!streaming) return ''
  const tool = [...messages].reverse().find(message => message.role === 'tool')
  if (!tool) return '请求已发出，正在等待服务响应…'
  const label = toolLabels[tool.tool_name] || '处理业务请求'
  return tool.tool_status === 'calling' ? `正在${label}…` : `${label}的数据已返回，正在等待下一步处理…`
}
