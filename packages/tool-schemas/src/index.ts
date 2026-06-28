export const toolSchemas = {
  createTask: {
    name: "create_task",
    description: "Create a task linked to an area or project.",
    requiresApproval: false,
  },
  proposeCodeRun: {
    name: "propose_code_run",
    description: "Prepare a safe coding run without applying real changes.",
    requiresApproval: true,
  },
} as const;

export type ToolName = keyof typeof toolSchemas;
