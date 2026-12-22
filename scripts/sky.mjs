// Draws the last year as a night sky: every day is a star, and the days with contributions shine.
//   GITHUB_TOKEN=... node scripts/sky.mjs <login> <output folder>
// The workflow's own token is enough: the calendar is public.
import { mkdir, readFile, writeFile } from "node:fs/promises";

const [login, folder = "dist"] = process.argv.slice(2);
// The sea is the last second of the header, before the sun comes back. Its horizon is at 83 % of the height
const VIEWS = { "": [846, 360], "-narrow": [420, 420] };
const HORIZON = 0.83;

async function calendar() {
  const query = `query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
    weeks{contributionDays{date weekday contributionCount}}}}}}`;
  const answer = await fetch("https://api.github.com/graphql", {
    method: "POST",
    headers: { authorization: `bearer ${process.env.GITHUB_TOKEN}`, "content-type": "application/json" },
    body: JSON.stringify({ query, variables: { login } }),
  });
  const body = await answer.json();
  if (!answer.ok || body.errors) throw new Error(`GitHub answered ${answer.status}: ${JSON.stringify(body.errors ?? body)}`);
  return body.data.user.contributionsCollection.contributionCalendar.weeks;
}

// A star keeps its place for as long as its day is in the picture
function scatter(date, salt) {
  let h = 2166136261 ^ salt;
  for (const c of date) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  h ^= h >>> 15; h = Math.imul(h, 2246822519); h ^= h >>> 13;
  return (h >>> 0) / 4294967296;
}

export function sky(weeks, sea, [W, H]) {
  const top = H * 0.08, bottom = H * (HORIZON - 0.12), n = (v) => +v.toFixed(1);
  const days = weeks.flatMap((week, w) => week.contributionDays.map((day) => ({
    count: day.contributionCount, date: day.date,
    x: n(18 + ((w + 0.5 + (scatter(day.date, 1) - 0.5) * 1.7) / weeks.length) * (W - 36)),
    y: n(top + ((day.weekday + 0.5 + (scatter(day.date, 2) - 0.5) * 1.5) / 7) * (bottom - top)),
  })));
  const quiet = days.filter((d) => !d.count), bright = days.filter((d) => d.count), most = Math.max(1, ...bright.map((d) => d.count));
  const dust = [[1, 0.34], [1.5, 0.5], [2.1, 0.62]].map(([size, light], i) => `<path d="${quiet.filter((d) => Math.floor(Math.sqrt(scatter(d.date, 4)) * 3) === 2 - i).map((d) => `M${d.x} ${d.y}h0`).join("")}" stroke-width="${size}" stroke-opacity="${light}"/>`).join("");
  // A constellation while there are few enough to follow the line
  const line = bright.length > 1 && bright.length <= 40 ? `<path d="M${bright.map((d) => `${d.x} ${d.y}`).join("L")}" fill="none" stroke="#bfe4f2" stroke-opacity=".34" stroke-width="1"/>` : "";
  const stars = bright.map((d) => {
    const r = n(1.7 + 2.1 * Math.sqrt(d.count / most)), late = `style="animation-delay:-${n(scatter(d.date, 3) * 6)}s"`;
    const depth = n(H * HORIZON + 5 + (1 - d.y / bottom) * H * 0.07);
    return `<g transform="translate(${d.x} ${d.y})"><g class="b" ${late}><circle r="${n(r * 6)}" fill="url(#g)"/><path d="M0 ${n(-r * 6.5)}V${n(r * 6.5)}" stroke="url(#v)" stroke-width="${n(r * 0.34)}"/><path d="M${n(-r * 6.5)} 0H${n(r * 6.5)}" stroke="url(#h)" stroke-width="${n(r * 0.34)}"/></g><circle r="${n(r * 1.9)}" fill="url(#s)"/></g><ellipse class="b" ${late} cx="${d.x}" cy="${depth}" rx="${n(r * 1.5)}" ry="${n(r * 3)}" fill="url(#g)"/>`;
  }).join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="A night sky over the sea with one star for each day of the last year">
<style>.b{animation:b 5s ease-in-out infinite alternate}@keyframes b{from{opacity:.5}to{opacity:1}}@media(prefers-reduced-motion:reduce){.b{animation:none}}</style>
<defs><radialGradient id="g"><stop stop-color="#d9f3ff" stop-opacity=".75"/><stop offset=".25" stop-color="#7fd0ee" stop-opacity=".28"/><stop offset="1" stop-color="#7fd0ee" stop-opacity="0"/></radialGradient><radialGradient id="s"><stop offset=".42" stop-color="#fff"/><stop offset="1" stop-color="#d9f3ff" stop-opacity="0"/></radialGradient>${["h", "v"].map((id) => `<linearGradient id="${id}" gradientUnits="userSpaceOnUse" ${id === "h" ? 'x1="-24" x2="24"' : 'x1="0" x2="0" y1="-24" y2="24"'}><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".85"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>`).join("")}<clipPath id="c"><rect width="${W}" height="${H}" rx="${n(W / 58)}"/></clipPath></defs>
<g clip-path="url(#c)"><image href="data:image/webp;base64,${sea}" width="${W}" height="${H}" preserveAspectRatio="xMaxYMid slice"/><g stroke="#d5e9f3" stroke-linecap="round">${dust}</g>${line}${stars}</g></svg>
`;
}

if (login) {
  const weeks = await calendar(), sea = await readFile(new URL("../assets/sea.webp", import.meta.url), "base64");
  await mkdir(folder, { recursive: true });
  for (const [name, view] of Object.entries(VIEWS)) await writeFile(`${folder}/sky${name}.svg`, sky(weeks, sea, view));
  console.log(`${weeks.flatMap((w) => w.contributionDays).filter((d) => d.contributionCount).length} bright stars`);
}
