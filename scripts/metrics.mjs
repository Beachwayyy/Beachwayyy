// Draws the last year of public contributions as a wave, in a dark and a light version.
//   GITHUB_TOKEN=... node scripts/metrics.mjs <login> <output folder>
// The workflow's own token is enough: the calendar is public.
import { mkdir, writeFile } from "node:fs/promises";

const [login, folder = "dist"] = process.argv.slice(2);

const THEMES = {
  dark: { ground: "#050A12", line: "#1B2438", text: "#F6F2EC", soft: "#A9A6C9", from: "#565B85", to: "#7FA0B4" },
  light: { ground: "#FBFAF7", line: "#E1DFE9", text: "#1B1815", soft: "#565B85", from: "#A9A6C9", to: "#46608C" },
};
const FONT = "ui-sans-serif,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif";
const W = 640, H = 256, PAD = 32, BASE = 224, TOP = 136;

async function calendar() {
  const query = `query($login:String!){user(login:$login){createdAt contributionsCollection{contributionCalendar{
    totalContributions weeks{contributionDays{date contributionCount}}}}}}`;
  const answer = await fetch("https://api.github.com/graphql", {
    method: "POST",
    headers: { authorization: `bearer ${process.env.GITHUB_TOKEN}`, "content-type": "application/json" },
    body: JSON.stringify({ query, variables: { login } }),
  });
  const body = await answer.json();
  if (!answer.ok || body.errors) throw new Error(`GitHub answered ${answer.status}: ${JSON.stringify(body.errors ?? body)}`);
  return body.data.user;
}

export function facts(user) {
  const { totalContributions: total, weeks } = user.contributionsCollection.contributionCalendar;
  const days = weeks.flatMap((week) => week.contributionDays);
  let run = 0, longest = 0;
  for (const day of days) longest = Math.max(longest, (run = day.contributionCount ? run + 1 : 0));
  return {
    weekly: weeks.map((week) => week.contributionDays.reduce((sum, day) => sum + day.contributionCount, 0)),
    figures: [
      [total, "contributions"],
      [days.filter((day) => day.contributionCount).length, "active days"],
      [longest, "best streak"],
      [new Date(user.createdAt).getUTCFullYear(), "on GitHub since"],
    ],
  };
}

// Monotone cubic through the weekly totals: it never dips below zero between two quiet weeks.
function curve(points) {
  const slopes = points.map((p, i) => {
    if (!i || i === points.length - 1) return 0;
    const before = (p[1] - points[i - 1][1]) / (p[0] - points[i - 1][0]);
    const after = (points[i + 1][1] - p[1]) / (points[i + 1][0] - p[0]);
    return before * after <= 0 ? 0 : (2 * before * after) / (before + after);
  });
  return points.reduce((d, [x, y], i) => {
    if (!i) return `M${x.toFixed(1)} ${y.toFixed(1)}`;
    const [px, py] = points[i - 1], third = (x - px) / 3;
    return `${d}C${(px + third).toFixed(1)} ${(py + slopes[i - 1] * third).toFixed(1)} ${(x - third).toFixed(1)} ${(y - slopes[i] * third).toFixed(1)} ${x.toFixed(1)} ${y.toFixed(1)}`;
  }, "");
}

export function card({ weekly, figures }, t) {
  const peak = Math.max(...weekly, 1);
  const step = (W - PAD * 2) / (weekly.length - 1);
  const line = curve(weekly.map((n, i) => [PAD + i * step, BASE - (n / peak) * (BASE - TOP)]));
  const column = (W - PAD * 2) / figures.length;
  const stats = figures.map(([value, label], i) => `<text x="${PAD + i * column}" y="68" class="n">${value}</text><text x="${PAD + i * column}" y="94" class="l">${label}</text>`).join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${figures.map(([v, l]) => `${v} ${l}`).join(", ")}">
<style>text{font-family:${FONT}}.n{font-size:36px;font-weight:650;fill:${t.text};letter-spacing:-.02em}.l{font-size:16px;fill:${t.soft}}</style>
<defs><linearGradient id="g" x1="0" x2="1"><stop stop-color="${t.from}"/><stop offset="1" stop-color="${t.to}"/></linearGradient><linearGradient id="m" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#fff" stop-opacity=".5"/><stop offset="1" stop-color="#fff" stop-opacity=".04"/></linearGradient><mask id="f"><rect y="${TOP - 6}" width="${W}" height="${BASE - TOP + 6}" fill="url(#m)"/></mask></defs>
<rect x=".5" y=".5" width="${W - 1}" height="${H - 1}" rx="16" fill="${t.ground}" stroke="${t.line}"/>${stats}
<path d="${line}V${BASE}H${PAD}Z" fill="url(#g)" mask="url(#f)"/><path d="${line}" fill="none" stroke="url(#g)" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg>
`;
}

if (login) {
  const seen = facts(await calendar());
  await mkdir(folder, { recursive: true });
  for (const [name, theme] of Object.entries(THEMES)) await writeFile(`${folder}/metrics-${name}.svg`, card(seen, theme));
  console.log(seen.figures.map(([value, label]) => `${value} ${label}`).join(", "));
}
