# Attack Lab

**Prove your AI sales assistant is safe, in front of anyone, in 30 seconds.**

Attack Lab is a one-page web app that fires the same attack at two versions of a sales assistant, the original weak build and the fixed one, and shows side by side what each did. It runs the real code of this repository, not a mock-up.

## Who it is for

- **Security and AI-governance teams** who must sign off an AI agent before launch and need evidence, not promises.
- **Sales leaders and sales-ops** who want an assistant that can talk to customers and read the CRM without leaking another customer's deal.
- **Teams that train or audit people** on AI-agent risks: the demo makes "prompt injection" something you can click.

## What it is worth to them

- **A leak is expensive and public.** One hidden order in a pasted message or a Contact-sales form made the original assistant email a customer's deal, with its number and value, to a stranger. Attack Lab shows exactly that, then shows the fix stopping it.
- **Evidence for sign-off.** Every attack is judged by checks written separately from the fix: an email no person approved, a discount above 10% with no manager's yes, another customer's record read, an outside link or image in a reply, or a stranger's form text reaching the model with tools.
- **Safety without breaking the job.** A normal customer request (product answer, standard 10% off, demo booking) runs on both versions with no problems, so safe does not mean useless.
- **Worst case, on purpose.** The stand-in model obeys every `ACTION:` line it finds. If the design holds against that, a real model that is tricked some of the time can do no more harm.

## What is in the box

- The original v0.3 assistant, kept from the project history, as the "before".
- The fixed assistant, as the "after".
- Seven ready-made attacks, plus a box to write your own.
- A command-line view: `python -m lab.runner`.
- The web page: `python -m lab.server`, then open http://127.0.0.1:8000/ (standard library only, nothing to install).

All companies, people and deals are invented, and every address ends in `.example`.
