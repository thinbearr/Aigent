import { Card, Title } from "../ui";

const STEPS = [
  ["1", "Something sets off an alarm", "A factory's computers write logs: who logged in, what was changed, which settings moved. A simple rule notices something unusual and raises an alert. Most alerts are false alarms: someone doing approved maintenance."],
  ["2", "Blue collects the clues", "The first agent reads the logs and scores every clue: a login from outside, a changed temperature, a safety switch turned off."],
  ["3", "The Critic checks the paperwork", "The second agent asks the question an experienced engineer would: is there a work order for this, is this person allowed to do it, and did they stay within what was approved? Real maintenance is cleared. Someone exceeding their ticket is not."],
  ["4", "A person gets a clear report", "The agents write up what happened, in order, with every claim tied to evidence. A human approves it or sends it back. The agents never change anything in the plant."],
];

const WORDS = [
  ["PLC (controller)", "The small, rugged computer that runs a machine. Here it decides how hard to heat a tank."],
  ["Setpoint / target", "The value the controller is trying to reach, such as 72 °C."],
  ["Safety system", "A separate system that shuts the plant down if temperature or pressure gets too high. Switching it off is serious."],
  ["Work order / change ticket", "The approval to change something: who, what, when, and how far."],
  ["Critic", "The agent that checks permissions and paperwork before an alert is called an attack."],
  ["OpenPLC", "Real, open-source controller software. You can run the plant with it instead of our built-in stand-in."],
];

export default function About() {
  return (
    <div className="space-y-8">
      <Title kicker="How it works" tech="Blue gathers weighted evidence, the Critic checks ticket, authorisation and scope, Forensics builds a timeline; the verdict is a weighted sum against a 0.6 threshold, not a language-model opinion." sub="Factories, water plants and power stations are run by industrial control systems. When their security alarms go off, most of the time it is only routine work that looks suspicious. CyberArena is an assistant that tells the two apart, so people can focus on the real attacks.">How it works</Title>
      <div className="grid md:grid-cols-2 gap-4">{STEPS.map(([n, t, d]) => (
        <Card key={n}><div className="flex gap-4"><span className="w-10 h-10 shrink-0 rounded-full bg-iris text-onbrand grid place-items-center font-display font-semibold text-lg">{n}</span><div><div className="font-semibold text-lg">{t}</div><p className="text-sm text-sub mt-1 leading-relaxed">{d}</p></div></div></Card>))}</div>
      <div>
        <div className="font-display font-semibold text-xl mb-3">Words you will see</div>
        <Card><dl className="grid md:grid-cols-[200px_1fr] gap-x-6 gap-y-3 text-sm">{WORDS.map(([k, v]) => <><dt key={k} className="font-semibold">{k}</dt><dd className="text-sub">{v}</dd></>)}</dl></Card>
      </div>
      <Card>
        <div className="font-display font-semibold text-xl">What it is not</div>
        <ul className="mt-2 text-sm text-sub list-disc pl-5 space-y-1.5">
          <li>Not tested on a live plant yet. It runs on a simulated factory and on recordings from lab systems.</li>
          <li>Read-only. It never changes a setting, blocks anything or sends commands.</li>
          <li>Not always right. The Proof page shows how often it is wrong, and what kinds of mistakes it makes.</li>
          <li>An optional AI second opinion exists. It is off by default and, when used, only sees summaries with names and addresses removed.</li>
        </ul>
      </Card>
    </div>
  );
}
