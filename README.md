This is a [Next.js](https://nextjs.org) project bootstrapped with [`create-next-app`](https://nextjs.org/docs/app/api-reference/cli/create-next-app).

## Getting Started

First, run the development server:

```bash
npm run dev
# or
yarn dev
# or
pnpm dev
# or
bun dev
```

Open [http://localhost:3000](http://localhost:3000) with your browser to see the result.

You can start editing the page by modifying `app/page.tsx`. The page auto-updates as you edit the file.

This project uses [`next/font`](https://nextjs.org/docs/app/building-your-application/optimizing/fonts) to automatically optimize and load [Geist](https://vercel.com/font), a new font family for Vercel.

## Learn More

To learn more about Next.js, take a look at the following resources:

- [Next.js Documentation](https://nextjs.org/docs) - learn about Next.js features and API.
- [Learn Next.js](https://nextjs.org/learn) - an interactive Next.js tutorial.

You can check out [the Next.js GitHub repository](https://github.com/vercel/next.js) - your feedback and contributions are welcome!

## Deploy on Vercel

The easiest way to deploy your Next.js app is to use the [Vercel Platform](https://vercel.com/new?utm_medium=default-template&filter=next.js&utm_source=create-next-app&utm_campaign=create-next-app-readme) from the creators of Next.js.

Check out our [Next.js deployment documentation](https://nextjs.org/docs/app/building-your-application/deploying) for more details.

## 波段管道的定时

- 主触发:Vercel 定时(`vercel.json`)每天 05:00 和 11:00 UTC 调用 `/api/cron/swing`,由它触发 GitHub Actions 的 Swing Pipeline 和看门狗。
- 备份:`.github/workflows/swing.yml` 里的 GitHub 定时。两边重复触发没有影响,脚本按讨论日去重。
- Vercel 需要两个环境变量:`CRON_SECRET`(任意长随机串)、`GITHUB_DISPATCH_TOKEN`(fine-grained token,只选本仓库,权限只给 Actions: Read and write)。没配之前只有 GitHub 备份定时在跑。
