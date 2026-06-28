export const forbiddenPathPatterns = [
  ".env",
  ".env.*",
  "**/.env",
  "**/.env.*",
  "*secret*",
  "*credential*",
  "*.pem",
  "*.key",
] as const;

export const forbiddenCommandPatterns = [
  "rm -rf",
  "del /s",
  "Remove-Item -Recurse",
  "git push",
  "git push --force",
  "npm publish",
  "deploy",
  "vercel deploy",
  "netlify deploy",
  "supabase db push",
] as const;

export const safetyRules = {
  requireApprovalForSensitiveActions: true,
  requireIsolatedWorkspaceForCodeEdits: true,
  allowedCodeIsolationModes: ["temp_dir", "temp_branch", "worktree"],
  allowDirectRealFileEdits: false,
  allowAutomaticDeploy: false,
  allowSecretFileAccess: false,
  allowGitPush: false,
} as const;
