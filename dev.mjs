// Local stand-in for Vercel: node --env-file=.env dev.mjs
import http from "node:http"; import { readFileSync } from "node:fs";
http.createServer(async (req, res) => {
  const p = req.url.split("?")[0];
  if (!/^\/api\/(prompt|tool|finish|hours)$/.test(p)) { res.setHeader("content-type", "text/html"); return res.end(readFileSync(p === "/results" ? "public/results.html" : "public/index.html")); }
  let b = ""; for await (const c of req) b += c;
  req.body = b ? JSON.parse(b) : {};
  res.status = (c) => ((res.statusCode = c), res);
  res.json = (o) => { res.setHeader("content-type", "application/json"); res.end(JSON.stringify(o)); };
  await (await import(`.${p}.mjs`)).default(req, res);
}).listen(4173, () => console.log("http://localhost:4173"));
