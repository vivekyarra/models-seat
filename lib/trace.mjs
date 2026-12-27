import * as Sentry from "@sentry/node";
import { SYSTEM, QUESTION, TOOL, TRUTH } from "./seat.mjs";

Sentry.init({ dsn: process.env.SENTRY_DSN, tracesSampleRate: 1, environment: process.env.VERCEL_ENV ?? "local",
  // Players are promised anonymity: no request spans, no IP address, no headers.
  defaultIntegrations: false,
  sendDefaultPii: false,
  dataCollection: { userInfo: false },
});

const est = (s) => Math.ceil(s.length / 4); // people have no tokenizer: about 4 characters a token

/** Send one person's session as an agent trace. turns: [{start, end, args, result}], times in ms. */
export async function sendHumanTrace({ id, turns, answer, start, end, docs }) {
  const messages = [{ role: "user", content: QUESTION }];
  const base = est(SYSTEM + JSON.stringify(TOOL));
  let traceId;
  Sentry.withIsolationScope(() => {
    Sentry.setUser({ id: "anonymous-player", ip_address: null });
    Sentry.setConversationId(id);
    Sentry.startSpanManual({
      op: "gen_ai.invoke_agent", name: "invoke_agent git-analyst", startTime: start, forceTransaction: true,
      attributes: {
        "gen_ai.conversation.id": id, "gen_ai.operation.name": "invoke_agent", "gen_ai.agent.name": "git-analyst", "gen_ai.request.model": "human",
        "seat.kind": "human", "seat.ui": 3, "seat.read_docs": docs === true, "seat.tool_version": "original", "seat.answer": answer,
        "seat.truth": TRUTH, "seat.correct": answer === TRUTH, "seat.tokens_estimated": true,
      },
    }, (root) => {
      traceId = root.spanContext().traceId;
      let cursor = start;
      const chat = (endTime, output) => {
        const span = Sentry.startInactiveSpan({
          op: "gen_ai.chat", name: "chat human", startTime: cursor,
          attributes: {
            "gen_ai.conversation.id": id, "gen_ai.operation.name": "chat", "gen_ai.request.model": "human", "gen_ai.response.model": "human",
            "gen_ai.system_instructions": SYSTEM,
            "gen_ai.input.messages": JSON.stringify(messages), "gen_ai.output.messages": JSON.stringify([output]),
            "gen_ai.usage.input_tokens": base + est(JSON.stringify(messages)), "gen_ai.usage.output_tokens": est(output.content),
          },
        });
        span.end(endTime);
        messages.push(output);
        cursor = endTime;
      };
      for (const t of turns) {
        chat(t.start, { role: "assistant", content: `git_log(${JSON.stringify(t.args)})` });
        const span = Sentry.startInactiveSpan({
          op: "gen_ai.execute_tool", name: "execute_tool git_log", startTime: t.start,
          attributes: {
            "gen_ai.conversation.id": id, "gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": "git_log",
            "gen_ai.tool.call.arguments": JSON.stringify(t.args), "gen_ai.tool.call.result": t.result.text,
            "seat.commits_returned": t.result.count,
            "seat.bare_date": /^\d{4}-\d\d?-\d\d?$/.test(t.args.start_timestamp ?? "") || /^\d{4}-\d\d?-\d\d?$/.test(t.args.end_timestamp ?? ""),
          },
        });
        span.end(t.end);
        messages.push({ role: "tool", content: t.result.text });
        cursor = t.end;
      }
      chat(end, { role: "assistant", content: `ANSWER: ${answer}` });
      root.end(end);
    });
  });
  await Sentry.flush(4000);
  return traceId;
}
