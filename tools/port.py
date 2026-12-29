#!/usr/bin/env python3
"""Reproducible mechanical port; semantic adaptations are reviewed overrides."""
import argparse
import hashlib
import json
import shlex
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
INCLUDE = ('agents', 'skills', 'references', 'scripts', 'assets')
BOOT = '\n> **Codex host:** Before using this document, read `${CAREER_ENGINE_ROOT}/CODEX-RUNTIME.md`. Resolve the root from this skill’s installed path. That contract replaces Claude-specific APIs, installation, personal-data discovery, and role spawning; all career doctrine, gates, and required reads below still apply.\n'

def translate(text):
    text = text.replace('${CLAUDE_PLUGIN_ROOT}', '${CAREER_ENGINE_ROOT}').replace('$CLAUDE_PLUGIN_ROOT', '$CAREER_ENGINE_ROOT')
    # Gate 2 must run from a relocated installation, regardless of shell cwd.
    return text.replace('python3 skills/gatekeeper-checks/scripts/pregate-lint.py',
                        'python3 "${CAREER_ENGINE_ROOT}/skills/gatekeeper-checks/scripts/pregate-lint.py"')

def add_bootstrap(text):
    if text.startswith('---\n') and '\n---' in text[4:]:
        end = text.index('\n---', 4) + 4
        return text[:end] + '\n' + BOOT + text[end:]
    return BOOT + text

def adapt_usage(target):
    """Guarded edits retain new upstream doctrine; changed anchors require review."""
    def replace(path, old, new):
        p = target / path
        text = p.read_text()
        if text.count(old) != 1:
            raise RuntimeError('Usage adaptation anchor changed; review required: ' + path)
        p.write_text(text.replace(old, new))
    post = 'skills/career-engine-orchestrator/orchestrator-post-run.md'
    replace(post, 'Actual token counts are appended by a Stop hook configured during setup — the hook writes to this same file when the session ends.',
            'Apply references/run-metrics-host.md for host-specific accounting and report delivery. No Claude Stop hook runs on Codex or ChatGPT.')
    replace(post, '"token_counts": "pending — written by Stop hook at session end"',
            '"token_counts": {"status": "unavailable", "reason": "Host exposes no verified run-scoped token measurement"},\n  "cost": {"status": "unavailable", "reason": "Verified usage and applicable pricing unavailable"}')
    replace(post, 'Set each agent count from the actual invocations this run. Leave `token_counts` as the literal string `"pending — written by Stop hook at session end"` — the hook replaces this value when the session closes.',
            'Set `agents_invoked` from actual logical role passes this run, retaining the legacy keys. Also record `execution` with separate `sequential_role_passes` and `spawned_agent_invocations` counts and evidence references, per references/run-metrics-host.md. Record verified usage only when available; otherwise retain explicit unavailable objects with concrete host-specific reasons.')
    replace(post, '## Final Chat Delivery',
            '## Final Chat Delivery\n\nApply references/run-metrics-host.md: verify the metrics file on clean and interrupted runs and link the verified artifact, or explicitly report failure with the prescribed fallback.')
    setup = target / 'skills/career-engine-setup/SKILL.md'
    text = setup.read_text()
    start = text.index('**Token usage tracking (optional but recommended):**')
    end = text.index('Confirm: "Phase 6 complete.', start)
    setup.write_text(text[:start] + '**Run usage reporting:**\n\nRead references/run-metrics-host.md. The structural run report is required after applicable pipelines, including interrupted runs. Codex and ChatGPT do not run Claude’s Stop hook. Explain unavailable token counts and cost explicitly; never configure a Claude hook as a fallback on these hosts.\n\n' + text[end:])

def adapt_cv_word_count(text):
    # Preserve Gate 2's language-neutral token definition and comment exclusion.
    # Fail closed if upstream changes these implementation sites on a later sync.
    replacements = {
        '    total, skipping = 0, False\n    for line in lines:':
        '    total, skipping = 0, False\n'
        '    lines = re.sub(r"<!--.*?-->", "", "\\n".join(lines), flags=re.DOTALL).splitlines()\n'
        '    for line in lines:',
        'if re.search(r"[A-Za-z0-9]", tok)':
        'if any(char.isalnum() for char in tok)',
    }
    for original, replacement in replacements.items():
        if text.count(original) != 1:
            raise RuntimeError('Upstream CV word-count implementation changed; review required')
        text = text.replace(original, replacement)
    return text

def adapt_intake_corrections(target):
    """Resolve legacy consumer wording against the explicit October 22 rules."""
    edits = {
        'skills/career-engine-intake/SKILL.md': (
            '**Confirmation pass — run immediately after this role\'s writes, before moving to the next role (this closes the past silent-drop; see the per-role sequencing rule above).**',
            ' **Schema eligibility applies to confirmation too:** exclude coach fields skipped under the no-matching-text-property rule from confirmation, retry, and unwritten-field reporting. Still require their coach output and the outreach-map details; all eligible mandatory properties retain the comparison, retry, and reporting gates below.'),
        'skills/database/SKILL.md': (
            '**Pipeline reads:**',
            '**Closure precedence:** the October 22 ATS rule governs every pipeline, including older fetch-ladder, prioritizer, and Edit summaries. A confirmed official ATS 404/410 or board-root redirect remains closed even if a mirror serves a copy; a mirror cannot reopen the official posting. A rendering failure without those verified responses remains a fetch problem and must be retried. In `Closed this run`, record the actual evidence observed (ATS response/redirect alone suffices under rule (c)); never claim an index check occurred if it did not. Include roles with no matching Closed option in this dedicated block as `NOT WRITTEN`, with prior Status, URL, and evidence, even when an older summary also lists them as skipped.\n\n'),
    }
    for relative, (anchor, addition) in edits.items():
        path = target / relative
        text = path.read_text()
        if text.count(anchor) != 1:
            raise RuntimeError('Intake correction anchor changed; review required: ' + relative)
        replacement = addition + anchor if relative == 'skills/database/SKILL.md' else anchor + addition
        text = text.replace(anchor, replacement, 1)
        path.write_text(text)

def adapt_linkedin_removal(target):
    discovery = target / "references/connector-discovery.md"
    if discovery.exists():
        coach = target / "agents/career-coach.md"
        anchor = "continue to step 2b (company careers page, ATS/board mirrors, exact-title search)."
        if coach.read_text().count(anchor) != 1 or "The one exception:" not in discovery.read_text():
            raise RuntimeError("LinkedIn removal consumer changed; review required")
        coach.write_text(coach.read_text().replace(anchor, "go directly to intake Step 0.5’s rungs 2–5 for every LinkedIn URL. Skip direct and rendering fetches of LinkedIn, including redirects. Preserve the once-per-run removal notice and LinkedIn-blocked outcome."))
        discovery.write_text(discovery.read_text() + "\nHost mapping for Codex and ChatGPT: ToolSearch means inspect the authorized tool catalog and available discovery capabilities by name and purpose, including aggregator schemas. Report unavailable discovery honestly. Apply section 2 before general retry instructions, including job searches. Preserve every required research dimension and never invent counts or reachability. Outreach actions are recommendations only.\n")
        return
    """Resolve legacy consumers against upstream's October 31 no-fetch policy."""
    edits = {
        'agents/career-coach.md': [
            ('Take the company and title from the row and continue to step 1 (company careers page, ATS/board mirrors, exact-title search).',
             'For every LinkedIn URL, with or without a job ID, take the company and title from the row and go directly to intake Step 0.5’s rungs 2–5 (job-data connectors, company careers page, ATS/board mirrors, exact-title search). Skip direct and rendering fetches of LinkedIn. Apply intake Step 0.5’s once-per-run removal notice and LinkedIn-blocked outcome when no public mirror is found.'),
            ('Try the Job URL directly. If blocked (LinkedIn login wall, gated portal, 403/redirect)',
             'Try a non-LinkedIn Job URL directly. If blocked (gated portal, 403/redirect)'),
            ('including JavaScript-rendered career pages and LinkedIn auth-walled postings. Call the strongest available on the Job URL.',
             'including JavaScript-rendered career pages. Call the strongest available on the non-LinkedIn Job URL. Never fetch a LinkedIn search hit or redirect destination; use search snippets only and find a public non-LinkedIn mirror.'),
        ],
        'skills/career-coach/coach-research.md': [
            ('## Research Phase',
             '## Research Phase\n\n**October 31 source policy (applies to every dimension, deep-scan, and self-check below):** per the upstream user’s “Yes, plan the removal,” never open or automatically fetch LinkedIn pages, including redirects. Historical LinkedIn examples below describe evidence types, not permission to access that host. Use search-result snippets only as hints; verify facts on company Team/About/Careers pages, public biographies, interviews, conference talks, and non-LinkedIn job boards. Preserve every required research dimension, location cross-version check, org-depth sweep, and confidence check. For LinkedIn People/location/headcount/tenure/hiring-history examples, seek the same evidence on those public sources; record unknown when unavailable and never invent counts or reachability. Org depth scans all relevant function titles on company/team pages and public bios, naming the sources actually checked in the confidence block; do not claim a LinkedIn scan. Degree, mutual connections, and LinkedIn reachability remain unverified; they cannot be prerequisites for choosing contacts. Outreach actions are “Find on LinkedIn and connect” for the user to perform manually, every row [LOW].'),
            ('Confirm they are reachable on LinkedIn (public profile, accepts connections). Action: Connect + short note.',
             'Record reachability as unverified. Action: Find on LinkedIn and connect.'),
            ('Action: Connect + note. Selection criteria in priority order: (a) 2nd degree with mutual connections; (b) same country as the user (`my_location` from `pipeline-preferences.json`); (c) active on LinkedIn (recent posts or activity visible); (d) function adjacent to the role (PMM for PM roles; BI/Analytics for data roles; etc.).',
             'Action: Find on LinkedIn and connect. Select using verifiable public evidence of the same country (`my_location`), public activity, and adjacent function (PMM for PM roles; BI/Analytics for data roles; etc.); degree and mutual connections remain unverified.'),
        ],
        'skills/career-coach/coach-analysis.md': [
            ('Review their LinkedIn posts, company blog articles, X/Twitter if public, and any published interviews',
             'Review company blog articles, public X/Twitter posts, and published interviews; LinkedIn search snippets are hints only, never open the page'),
            ("Search LinkedIn for the company's recruiter or talent team — cross-reference any name visible on the job posting.",
             "Search company Team/About pages, public bios, and search-result snippets for the company's recruiter or talent team — cross-reference any name visible on the job posting; never open LinkedIn pages."),
            ('**Search LinkedIn for the company** and scan **all** people with {{USER_PROFESSION}} titles — not just the most senior one.',
             '**Search company Team/About pages, public bios, and conference/interview sources** and scan **all** people with {{USER_PROFESSION}} titles — not just the most senior one. LinkedIn search-result snippets are hints only; never open LinkedIn pages. Record evidence sources actually checked, flag incomplete coverage, and never invent team members.'),
        ],
        'skills/career-coach/coach-output.md': [
            ('| <Name, Title> | Connect + short note | <1 sentence: role relationship + one specific engagement hook> | LinkedIn | [HIGH/MEDIUM/LOW] |',
             '| <Name, Title> | Find on LinkedIn and connect | <1 sentence: role relationship + one specific engagement hook> | LinkedIn (manual; reachability unverified) | [LOW] |'),
            ('| <Name, Title> | Connect + note | <1 sentence: advocate rationale + hook> | LinkedIn | [HIGH/MEDIUM/LOW] |',
             '| <Name, Title> | Find on LinkedIn and connect | <1 sentence: advocate rationale + hook> | LinkedIn (manual; reachability unverified) | [LOW] |'),
        ],
    }
    for relative, replacements in edits.items():
        path = target / relative
        text = path.read_text()
        for old, new in replacements:
            if text.count(old) != 1:
                raise RuntimeError('LinkedIn removal consumer changed; review required: ' + relative)
            text = text.replace(old, new, 1)
        path.write_text(text)

def adapt_job_discovery(target):
    """Bind upstream tool discovery to the actual host; retain the full ladder."""
    mapping = (
        '\n**Job-tool discovery on this host:** `ToolSearch` means inspect the actual '
        'host tool catalog and use its available capability-search facility, if any; '
        'it is not a literal callable API. Search for the extraction and job-search '
        'keywords in intake Step 0.5, inspect returned schemas and provider descriptions, '
        'and invoke only real available tools. If discovery is unavailable, inspect '
        'all exposed tool descriptions and record that limitation; never claim hidden '
        'connectors were checked. Provider connection commands such as claude mcp add '
        'and Customize → Connectors describe the upstream host, not Codex or ChatGPT. '
        'Preserve the up-to-three relevant, non-blocking connector suggestions when none '
        'is connected; use actual host connection/plugin-management capabilities and '
        'verified provider support for setup instructions. Never present a Claude '
        'command as a Codex or ChatGPT command. If no supported connection method can '
        'be verified, name the suggested provider and its public endpoint, mark the '
        'host-specific connect instruction unavailable, and continue without claiming '
        'a connection was created. Record the tools discovered, queries actually made, '
        'results and unavailable capabilities this run. Provider examples do not '
        'establish installed connectors. Preserve rung 2’s queries to every discovered '
        'job-data connector with company + exact title, then company alone, subject to section 2 of references/connector-discovery.md. Complete every relevant connector search before stopping '
        'when usable matching live content is found as the ladder requires. Never '
        'query linkedin-mcp or fetch linkedin.com through any tool. An unavailable '
        'tool falls through as prescribed; an unexecuted search is never evidence '
        'of no matching listing.\n'
    )
    for relative in ('skills/career-engine-intake/SKILL.md',
                     'agents/role-prioritizer.md', 'agents/career-coach.md',
                     'agents/source-open-roles.md', 'skills/source-open-roles/SKILL.md',
                     'references/job-sourcing-mcp-registry.md'):
        path = target / relative
        text = path.read_text()
        if relative == 'agents/career-coach.md':
            mapping_here = mapping + (
                '\n**JD ladder precedence:** for standalone, inline, and incomplete-queue '
                'fallbacks, read and execute skills/career-engine-intake/SKILL.md '
                'Step 0.5’s current ladder before using the older numbered summary '
                'below. The November 4 job-data-connector rung applies to every '
                'failed fetch, LinkedIn links, and rows without URLs. Preserve '
                'user-note precedence, match and liveness checks, closure rules, '
                'fetch markers, alternate URLs, and captured versions.\n')
        elif relative == 'agents/role-prioritizer.md':
            mapping_here = mapping + (
                '\n**Role scope:** perform this role sequentially without spawning '
                'nested agents. The upstream disallowedTools metadata is not a '
                'host permission boundary; the no-Agent and no-linkedin-mcp '
                'restrictions are explicit role instructions. Preserve the Path B '
                'stop-and-report gate when safe delegation is unavailable.\n')
        else:
            mapping_here = mapping
        if relative.startswith('references/'):
            path.write_text(text + mapping_here)
        else:
            if text.count(BOOT) != 1:
                raise RuntimeError('Job discovery host bootstrap changed: ' + relative)
            path.write_text(text.replace(BOOT, BOOT + mapping_here, 1))


def adapt_run_records(target):
    mapping = ('\n**Run-records host execution:** Before setup or closing-run records, '
               'read references/run-records-host.md. Use the actual Codex filesystem '
               'or ChatGPT private Data Analysis runtime, preserve the configured '
               'schema and readback gates, and keep interrupted-run scratch.\n')
    for relative in ('skills/run-records/SKILL.md', 'skills/career-engine-setup/SKILL.md'):
        path = target / relative
        text = path.read_text()
        if text.count(BOOT) != 1:
            raise RuntimeError('Run records host bootstrap changed: ' + relative)
        path.write_text(text.replace(BOOT, BOOT + mapping, 1))
    # The Claude Stop-hook explanation is inapplicable; the destination stays.
    relative = 'skills/career-engine-orchestrator/orchestrator-post-run.md'
    path = target / relative
    text = path.read_text()
    old = 'It is written there directly, never moved later, because the Stop hook finds the file by the path of this write.'
    new = 'Write it directly to agent_data_folder, never move it later. Apply references/run-metrics-host.md for verified host accounting.'
    if text.count(old) != 1:
        raise RuntimeError('Run metrics destination anchor changed; review required')
    path.write_text(text.replace(old, new))


def preserve_stop_policy(source, target):
    # Codex has no prompt Stop hook. Preserve its career policy as required
    # runtime guidance instead of dropping it with the Claude hook API.
    upstream_hooks = json.loads((source / 'hooks/hooks.json').read_text())
    stop_prompts = [translate(h['prompt'])
                    for group in upstream_hooks.get('hooks', {}).get('Stop', [])
                    for h in group['hooks'] if h.get('type') == 'prompt']
    if not stop_prompts:
        raise RuntimeError('Upstream Stop policy missing; review required')
    policy_path = 'references/upstream-stop-policy.md'
    (target / policy_path).write_text(
        '# Upstream queue-completion policy\n\n'
        'Read and apply this policy through CODEX-RUNTIME.md. The quoted upstream '
        'prompt is instruction-level guidance on Codex, not an installed Stop hook. '
        'Claude tool names and response JSON describe the upstream host; continue '
        'the authorized queue using available Codex tools and preserve genuine blockers.\n\n'
        + '\n\n'.join(stop_prompts) + '\n')
    # Keep relational assertions checking the actual preserved policy. Only
    # references to the replaced hook file move; all terms and siblings remain.
    parity_path = target / 'scripts/qa-parity.json'
    parity = json.loads(parity_path.read_text())
    for assertion in parity.get('defined_terms', []):
        if 'hooks/hooks.json' in assertion['files']:
            if assertion['term'].lower() not in '\n'.join(stop_prompts).lower():
                raise RuntimeError('Unmapped upstream hook assertion: ' + assertion['id'])
            assertion['files'] = [policy_path if f == 'hooks/hooks.json' else f
                                  for f in assertion['files']]
    parity_path.write_text(json.dumps(parity, indent=2) + '\n')

def generate(source):
    source = source.resolve()
    commit = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
    target = ROOT / 'plugin'
    if target.exists():
        shutil.rmtree(target)
    target.mkdir()
    for item in INCLUDE:
        shutil.copytree(source / item, target / item, ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    for p in target.rglob('*'):
        if p.is_file() and p.suffix in ('.md','.sh','.py','.json'):
            text = translate(p.read_text())
            if p.relative_to(target).as_posix() == 'skills/gatekeeper-checks/scripts/pregate-lint.py':
                text = adapt_cv_word_count(text)
            if p.name == 'SKILL.md' or (p.parent.name == 'agents' and p.suffix == '.md'):
                text = add_bootstrap(text)
            if p.relative_to(target).as_posix() == 'agents/qa-plugin.md':
                text = add_bootstrap(text.replace(BOOT, '\n> **Codex QA entrypoint:** Read `${CAREER_ENGINE_ROOT}/CODEX-QA.md` and run its Codex compatibility checklist first. The original checklist below remains the supplemental career-doctrine catalog; map its Claude host procedures through CODEX-QA.md. Report Codex compatibility separately from upstream semantic parity.\n',1))
            p.write_text(text)
    # Native plugin recognition by the retained guard.
    guard = target / 'scripts/block-personal-data-writes.sh'
    guard.write_text(guard.read_text().replace('".claude-plugin"', '".codex-plugin"'))
    # The source checkout is a marketplace, while installed bundles have a
    # native plugin manifest. Preserve both boundaries without treating an
    # unrelated marketplace as Career Engine. Keep the upstream plugin-name
    # check and nearest-manifest boundary intact.
    anchor = '        parent = os.path.dirname(cur)\n'
    guard_text = guard.read_text()
    if guard_text.count(anchor) != 1:
        raise RuntimeError('Upstream guard root traversal changed; review required')
    marketplace_check = '''        marketplace = os.path.join(cur, ".agents", "plugins", "marketplace.json")
        if os.path.isfile(marketplace):
            try:
                with open(marketplace, encoding="utf-8") as fh:
                    catalog = json.load(fh)
                if catalog.get("name") == "cheyfitz-codex" and any(
                    entry.get("name") == "career-engine"
                    and entry.get("source") == {"source": "local", "path": "./plugin"}
                    for entry in catalog.get("plugins", [])
                ):
                    return cur
            except Exception:
                pass
            return None
'''
    guard.write_text(guard_text.replace(anchor, marketplace_check + anchor, 1))
    # QA test fixtures exercise the same native plugin-recognition path.
    tests = target / 'scripts/test-personal-data-guard.sh'
    tests.write_text(tests.read_text().replace('.claude-plugin', '.codex-plugin'))
    for agent in sorted((source / 'agents').glob('*.md')):
        name = 'role-' + agent.stem
        path = target / 'skills' / name / 'SKILL.md'
        path.parent.mkdir(parents=True)
        path.write_text('---\nname: '+name+'\ndescription: Execute the '+agent.stem+' role in the Career Engine pipeline on Codex.\n---\n'+BOOT+'\nRead `${CAREER_ENGINE_ROOT}/agents/'+agent.name+'` and execute that role with the supplied inputs and file-based output protocol. Its frontmatter describes the upstream host; use the Codex runtime contract for tool access and role execution.\n')
    (target / 'CODEX-RUNTIME.md').write_text((ROOT / 'codex/runtime.md').read_text())
    (target / 'CODEX-QA.md').write_text((ROOT / 'codex/qa-plugin.md').read_text())
    (target / 'UPDATE-CONTRACT.md').write_text((ROOT / 'codex/update-contract.md').read_text())
    (target / 'UPSTREAM.md').write_text('Source: https://github.com/spinningrachel/career-engine-claude\nCommit: '+commit+'\nMIT; original authorship preserved in LICENSE.\n')
    shutil.copy2(source / 'LICENSE', target / 'LICENSE')
    shutil.copy2(source / 'LICENSE', ROOT / 'LICENSE')
    (target / 'README.md').write_text(translate((source / 'README.md').read_text()))
    (target / 'CLAUDE.md').write_text(translate((source / 'CLAUDE.md').read_text()))
    (target / 'CONNECTORS.md').write_text(translate((source / 'CONNECTORS.md').read_text()))
    (target / '.codex-plugin').mkdir()
    adapter_files=[Path(__file__),*(ROOT/'codex').rglob('*')]
    adapter_hash=hashlib.sha256(b''.join(p.relative_to(ROOT).as_posix().encode()+p.read_bytes() for p in sorted(adapter_files) if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc')).hexdigest()[:12]
    version='1.0.0+upstream.'+commit[:12]+'.codex.'+adapter_hash
    manifest = {'name':'career-engine','version':version,'description':'Career management, tailored CVs, cover letters, and DOCX export for Codex.','skills':'./skills','hooks':'./hooks/hooks.json','interface':{'displayName':'Career Engine','shortDescription':'Career workflows and document exports for Codex','developerName':'Rachel Cheyfitz','category':'Productivity','defaultPrompt':'Use $career-engine to help with my career workflow.'}}
    (target / '.codex-plugin/plugin.json').write_text(json.dumps(manifest,indent=2)+'\n')
    hook = {'hooks':{'PreToolUse':[{'matcher':'.*','hooks':[{'type':'command','command':'python3 "${PLUGIN_ROOT}/scripts/codex-personal-data-hook.py"','timeout':10}]}]}}
    (target / 'hooks').mkdir(exist_ok=True)
    (target / 'hooks/hooks.json').write_text(json.dumps(hook,indent=2)+'\n')
    hook['hooks']['PreToolUse'].append({'matcher':'request_user_input|request_user_input_async|AskUserQuestion','hooks':[{'type':'command','command':'python3 "${PLUGIN_ROOT}/scripts/codex-question-gate.py"','timeout':10}]})
    (target / 'hooks/hooks.json').write_text(json.dumps(hook,indent=2)+'\n')
    shutil.copy2(ROOT / 'codex/personal-data-hook.py', target / 'scripts/codex-personal-data-hook.py')
    shutil.copy2(ROOT / 'codex/question-gate.py', target / 'scripts/codex-question-gate.py')
    preserve_stop_policy(source, target)
    # Keep all career-doctrine assertions. Replace six Claude hook API assertions
    # with their native equivalents; an upstream assertion change stops generation.
    qa=target/'scripts/qa-mechanical.sh'
    lines=qa.read_text().splitlines()
    adaptations=[
        ('"log-token-usage.sh"', 'expect_ge "21t" "hooks/hooks.json" "codex-personal-data-hook.py" 1'),
        ("'\"type\": \"prompt\"'", 'expect_ge "21t" "hooks/hooks.json" "codex-question-gate.py" 1'),
        ('"last_assistant_message"', 'expect_ge "21t" "scripts/codex-question-gate.py" "transcript_path" 1'),
        ("'ok", 'expect_ge "21t" "scripts/codex-question-gate.py" "permissionDecision" 1'),
        ('AskUserQuestion', 'expect_ge "21t" "hooks/hooks.json" "request_user_input" 1'),
        ('gate-ask-user-question.sh', 'expect_ge "21t" "scripts/codex-question-gate.py" "gate-ask-user-question.sh" 1'),
    ]
    for needle,replacement in adaptations:
        found=[i for i,line in enumerate(lines) if line.startswith('expect_ge "21t" "hooks/hooks.json"') and needle in line]
        if len(found)!=1:
            raise RuntimeError('Upstream host-hook assertion changed; review required: '+needle)
        lines[found[0]]=replacement
    # New doctrine checks can cite the Stop prompt too. Preserve each check's
    # pattern and count, pointing literal policy checks at the retained text.
    policy = (target / 'references/upstream-stop-policy.md').read_text()
    for i, line in enumerate(lines):
        if line.startswith('expect_ge ') and '"hooks/hooks.json"' in line:
            args = shlex.split(line)
            if len(args) == 5 and args[3] in policy:
                lines[i] = line.replace('"hooks/hooks.json"', '"references/upstream-stop-policy.md"', 1)
    qa.write_text('\n'.join(lines)+'\n')
    # Claude duplicates versions in two manifests. Codex's marketplace format
    # has no version field: validate the actual native cache key and provenance.
    text = qa.read_text()
    start = text.find('V_PLUGIN=$(python3 ')
    if start >= 0:
        end_marker = 'expect_ge "73" "scripts/check-invariants.sh"'
        end = text.find(end_marker, start)
        block = text[start:end]
        if end < 0 or '.claude-plugin/plugin.json' not in block or '.claude-plugin/marketplace.json' not in block:
            raise RuntimeError('Upstream version assertion changed; native mapping review required')
        replacement = ('if python3 "$(dirname "$0")/check-native-version.py" "$TARGET"; then report "73" 1 "";\n'
                       'else report "73" 0 "native cache version/provenance invalid"; fi\n')
        qa.write_text(text[:start] + replacement + text[end:])
    shutil.copy2(ROOT / 'codex/native-version.py', target / 'scripts/check-native-version.py')
    # Resolve the reviewed upstream cleanup contradiction without allowing any
    # write to an archived, trashed, or status-changed page. Match the exact
    # conflicting clause so future upstream edits are not broadly rewritten.
    role_path = target / 'agents/role-prioritizer.md'
    role = role_path.read_text()
    conflicting = "**First, release unfinished claims (2026-10-21):** set `Agent Status = No Status` on every role claimed in Step 1 that did not get its Step 3 write (skipped, failed, archived mid-run). Never touch a role this run did not claim."
    resolved = "**First, release unfinished claims (2026-10-21):** for each role claimed in Step 1 that did not get its Step 3 write (skipped or failed), re-fetch the page immediately before cleanup. Set `Agent Status = No Status` only for this run's own unfinished claim when the page is live (not archived/trashed), its Status still matches the target from Step 0, and its Agent Status is still In Progress. If archived/trashed, Status-changed, inaccessible, or no longer this run's claim, make no write, never unarchive it, and report `claim not released — page archived/changed or ownership unverified` with the role in Step 4. Report cleanup failures too; never claim release succeeded without its result. The archival and liveness gates take precedence over cleanup. Never touch a role this run did not claim."
    if conflicting in role:
        role_path.write_text(role.replace(conflicting, resolved, 1))
        shared = target / 'skills/database/SKILL.md'
        shared_text = shared.read_text()
        release_rule = "Never clear a claim another session wrote."
        if shared_text.count(release_rule) != 1:
            raise RuntimeError('Upstream shared claim release rule changed; review required')
        shared.write_text(shared_text.replace(release_rule, release_rule + " **Cleanup safety:** wrap-up releases are still writes: re-fetch first, release only this run's own unfinished claim on a live page whose target Status is unchanged, and never write to or unarchive archived/trashed pages. When cleanup is unsafe, unavailable, or fails, leave the page untouched and name the unreleased claim and reason in the run report. Cleanup never overrides the adapter's liveness gate.", 1))
    overrides = ROOT / 'codex/overrides'
    if overrides.exists():
        for p in overrides.rglob('*'):
            if p.is_file():
                if p.name == '.gitkeep':
                    continue
                out = target / p.relative_to(overrides)
                out.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(p,out)
    adapt_usage(target)
    adapt_intake_corrections(target)
    adapt_linkedin_removal(target)
    adapt_job_discovery(target)
    adapt_run_records(target)
    hashes = {str(p.relative_to(target)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(target.rglob('*')) if p.is_file()}
    (ROOT / 'upstream-lock.json').write_text(json.dumps({'repository':'spinningrachel/career-engine-claude','commit':commit,'generated_sha256':hashes},indent=2)+'\n')
    print('Ported',commit,'to',target,':',len(hashes),'files')

if __name__ == '__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--source',type=Path,required=True)
    generate(ap.parse_args().source)
