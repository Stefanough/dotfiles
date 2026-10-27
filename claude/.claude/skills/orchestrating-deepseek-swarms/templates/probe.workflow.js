// Re-probe what a unit can actually reach. Run it after creating or editing an agent type,
// in a session started after the edit. A bound unit reports no mcp__ tools and no ToolSearch.
export const meta = {
  name: 'probe-unit-tools',
  description: 'Report the tools a third-party-model unit can see and whether MCP is reachable',
  phases: [{ title: 'Probe', detail: 'list visible tools; try one harmless MCP call', model: 'deepseek-v4.1-flash' }],
}

const MODEL = 'deepseek-v4.1-flash'
const AGENT_TYPE = 'swarm-unit' // set to undefined to probe a default unit
const HARMLESS_MCP_TOOL = 'mcp__<server>__<read-only tool>'

const SCHEMA = {
  type: 'object',
  properties: {
    tool_names: { type: 'array', items: { type: 'string' } },
    mcp_tools_visible: { type: 'integer' },
    toolsearch_available: { type: 'boolean' },
    mcp_call_result: { type: 'string' },
  },
  required: ['tool_names', 'mcp_tools_visible', 'toolsearch_available', 'mcp_call_result'],
}

return await agent(
  'Harness capability probe. Do not modify files or run network commands. ' +
    '1) List the exact names of every tool available to you, including deferred tools you can see named. ' +
    '2) Count the names starting with mcp__. ' +
    `3) If ToolSearch exists, call it with "select:${HARMLESS_MCP_TOOL}". ` +
    `4) If ${HARMLESS_MCP_TOOL} is then callable, call it once with minimal harmless input and report "succeeded" or the error; otherwise report "not callable".`,
  { label: 'probe', phase: 'Probe', model: MODEL, ...(AGENT_TYPE ? { agentType: AGENT_TYPE } : {}), effort: 'low', schema: SCHEMA },
)
