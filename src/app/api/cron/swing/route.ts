import { NextRequest, NextResponse } from "next/server";

// Vercel 定时(vercel.json)→ 触发 GitHub Actions 的波段管道和看门狗。
// GitHub 自带的定时常延迟数小时,手动触发(workflow_dispatch)则是立即排队。波段管道按讨论日去重,多触发无害。
// 需要环境变量:CRON_SECRET(Vercel 会自动放进 Authorization 头)、GITHUB_DISPATCH_TOKEN(只给本仓库 Actions 读写权限)。
export const dynamic = "force-dynamic";

const REPO = "RobertJi/stock-intel";
const JOBS = [
  { workflow: "swing.yml", mode: "signals" },
  { workflow: "radar.yml", mode: "watchdog" },
];

export async function GET(req: NextRequest) {
  const secret = process.env.CRON_SECRET;
  if (!secret || req.headers.get("authorization") !== `Bearer ${secret}`) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }
  const token = process.env.GITHUB_DISPATCH_TOKEN;
  if (!token) return NextResponse.json({ error: "GITHUB_DISPATCH_TOKEN 未配置" }, { status: 500 });

  const results = await Promise.all(
    JOBS.map(async ({ workflow, mode }) => {
      try {
        const res = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${workflow}/dispatches`, {
          method: "POST",
          headers: {
            Authorization: `Bearer ${token}`,
            Accept: "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "stock-intel-cron",
          },
          body: JSON.stringify({ ref: "main", inputs: { mode } }),
          signal: AbortSignal.timeout(10_000),
        });
        return { workflow, ok: res.ok, status: res.status };
      } catch (e) {
        return { workflow, ok: false, status: 0, error: String(e) };
      }
    })
  );
  const ok = results.every((r) => r.ok);
  if (!ok) console.error("cron dispatch failed", results);
  return NextResponse.json({ ok, results }, { status: ok ? 200 : 502 });
}
