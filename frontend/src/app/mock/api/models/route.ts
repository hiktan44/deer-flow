export function GET() {
  return Response.json({
    models: [
      {
        id: "doubao-seed-1.8",
        name: "doubao-seed-1.8",
        display_name: "Doubao Seed 1.8",
        supports_thinking: true,
      },
      {
        id: "deepseek-v3.2",
        name: "deepseek-v3.2",
        display_name: "DeepSeek v3.2",
        supports_thinking: true,
      },
      {
        id: "gpt-5",
        name: "gpt-5",
        display_name: "GPT-5",
        supports_thinking: true,
      },
      {
        id: "gemini-4-neon",
        name: "gemini-4-neon",
        display_name: "Gemini 4 Neon",
        supports_thinking: true,
      },
      {
        id: "gemini-4-hydrogen",
        name: "gemini-4-hydrogen",
        display_name: "Gemini 4 Hydrogen",
        supports_thinking: true,
      },
    ],
  });
}
