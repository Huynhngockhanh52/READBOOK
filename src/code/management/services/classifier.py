"""A first guess at a book's fields from its title and old folder.

Guesses are marked fields_auto = 1 so the UI can show them as unreviewed. Summaries written by
Claude (see metadata.py) or edits made in the app replace them."""
from __future__ import annotations

import re
import sqlite3

from app.db import transaction
from management.repositories import books as books_repo
from management.repositories import fields as fields_repo

MAX_GUESSES = 2
FALLBACK = "Uncategorized"

# top-level fields of taxonomy.txt
FOUND, OFF, MRE, DEF = ("Cybersecurity Foundations", "Offensive Security", "Malware & Reverse Engineering",
                        "Defensive Security")
APP, DFIR = "Application & Cloud Security", "Digital Forensics & Incident Response"
CIP, CRY, CHAIN = "Cybercrime, Intelligence & Privacy", "Cryptography", "Blockchain & Cryptocurrency"
AISEC, ML, LLM, AGENT = "AI Security", "Machine Learning & Deep Learning", "Large Language Models", "AI Agents"
NET, OS, CLOUD = "Computer Networking", "Operating Systems & Administration", "Cloud & DevOps"
SWE, DATA, HW = "Software Engineering", "Data Science & Engineering", "Hardware & Embedded Systems"
EDU, BIZ = "Education & Research", "Technology, Business & Society"
PEN, WEB = f"{OFF}/Penetration Testing", f"{OFF}/Web Application Security"
RED, RE = f"{OFF}/Red Teaming & Adversary Emulation", f"{MRE}/Reverse Engineering"
VULN, MALW = f"{MRE}/Vulnerability Research & Exploitation", f"{MRE}/Malware Analysis"
SOC, ARCH = f"{DEF}/Security Operations", f"{DEF}/Security Architecture"
PRIV, LLMF = f"{CIP}/Privacy & Anonymity", f"{LLM}/LLM Foundations & Architecture"
ASE = f"{AGENT}/AI-Assisted Software Engineering"

# (regex on the lower-case title, field path). Order matters: specific rules first.
TITLE_RULES: list[tuple[str, str]] = [
    # forensics, incident response, cybercrime
    (r"lnicst|icdf2c|cyber forensics|standards, and techniques|advancements in cybercrime",
     f"{DFIR}/Forensics Research & Standards"),
    (r"cybercrime|digital deviance|computer crime|cybercriminals", f"{CIP}/Cybercrime & Criminology"),
    (r"memory forensics", f"{DFIR}/Memory Forensics"),
    (r"android forensics", f"{DFIR}/Mobile Forensics/Android Forensics"),
    (r"ios forensics", f"{DFIR}/Mobile Forensics/iOS Forensics"),
    (r"mobile forensics|ios and android", f"{DFIR}/Mobile Forensics"),
    (r"network forensics", f"{DFIR}/Network Forensics"),
    (r"windows forensics", f"{DFIR}/Computer Forensics/Windows Forensics"),
    (r"encase|forensics with kali|data recovery", f"{DFIR}/Computer Forensics/Forensic Toolkits"),
    (r"incident response", f"{DFIR}/Incident Response"),
    (r"forensic|chfi|digital evidence", f"{DFIR}/Computer Forensics"),
    # malware, reverse engineering, exploitation
    (r"ransomware", f"{MALW}/Ransomware"),
    (r"malware development|evasive", f"{MRE}/Malware Development & Evasion"),
    (r"malware data science", f"{AISEC}/AI for Cybersecurity/Defensive AI"),
    (r"mac malware|android malware", f"{MALW}/macOS & Mobile Malware"),
    (r"malware", MALW),
    (r"fuzzing", f"{VULN}/Fuzzing"),
    (r"exploitation|zero day|exploit", VULN),
    (r"mobile app reverse", f"{RE}/Mobile App Reverse Engineering"),
    (r"binary analysis|heavy wizardry", f"{RE}/Binary Analysis"),
    (r"reverse.engineering|ghidra", RE),
    # cryptography and blockchain (before "hacking")
    (r"hacking cryptography|cryptanalysis", f"{CRY}/Cryptanalysis & Attacks"),
    (r"quantum", f"{CRY}/Quantum & Post-Quantum Cryptography"),
    (r"embedded systems security", f"{CRY}/Applied Cryptography"),
    (r"cryptograph.*(python|developer|cryptool)|python.*cryptograph|elliptic curve", f"{CRY}/Applied Cryptography"),
    (r"cryptograph", f"{CRY}/Cryptography Fundamentals"),
    (r"bitcoin|lightning", f"{CHAIN}/Bitcoin & Lightning Network"),
    (r"ethereum|smart contract", f"{CHAIN}/Ethereum & Smart Contracts"),
    (r"blockchain|defi|\bcrypto\b", f"{CHAIN}/Blockchain Development & DeFi"),
    # AI security (before offensive security and the generic AI rules)
    (r"adversarial ai|adversarial machine", f"{AISEC}/Security of AI Systems/Adversarial Machine Learning"),
    (r"llm security|privacy and security for large", f"{AISEC}/Security of AI Systems/LLM Security & Privacy"),
    (r"ai agents for offensive", f"{AISEC}/AI for Cybersecurity/Offensive AI"),
    (r"generative ai for cyber|\bai\b.*(cyber|defen)", f"{AISEC}/AI for Cybersecurity/Defensive AI"),
    # offensive security
    (r"social engineering", f"{OFF}/Social Engineering"),
    (r"bug bounty|bug hunting", f"{WEB}/Bug Bounty"),
    (r"web app|web hacking|owasp|web security|grokking web", f"{WEB}/Web App Testing"),
    (r"adversary emulation", f"{RED}/Adversary Emulation"),
    (r"purple team", f"{RED}/Purple Teaming"),
    (r"red team|metasploit", RED),
    (r"attack surface|reconnaissance", f"{PEN}/Reconnaissance & Attack Surface"),
    (r"black hat bash|shell scripting for pentest|offensive security using python|linux basics for hackers",
     f"{PEN}/Offensive Scripting"),
    (r"drone", f"{HW}/Drones & Robotics"),
    (r"kali|pentest|penetration|oscp|pwk|hacker playbook|ethical hacking|hacking", f"{PEN}/Methodology & Kali Linux"),
    # intelligence, privacy, identity
    (r"osint|open source intelligence|mining the social web", f"{CIP}/OSINT"),
    (r"anonymity|\btor\b", f"{PRIV}/Anonymity & Tor"),
    (r"anonymization", f"{PRIV}/Privacy Engineering & Anonymization"),
    (r"terrorism|disinformation|propaganda|influence operation", f"{CIP}/Disinformation & Influence Operations"),
    (r"espionage|counterintelligence|cyberwar|secrecy|chasing shadows|digital defence",
     f"{CIP}/Cyber Warfare & Intelligence"),
    (r"authorization|authentication|biometric|identity", f"{DEF}/Identity, Authentication & Biometrics"),
    # foundations and defensive security
    (r"\bceh\b", f"{FOUND}/Certifications/Ethical Hacking Certifications"),
    (r"network\+|comptia network", f"{FOUND}/Certifications/Networking Certifications"),
    (r"cissp|casp|certified information", f"{FOUND}/Certifications/Security Management Certifications"),
    (r"career", f"{FOUND}/Careers"),
    (r"powershell automation|security automation|\bsoar\b|cybersecurity ops with bash", f"{DEF}/Security Automation & SOAR"),
    (r"threat hunting|detection engineering|mitre att&ck framework", f"{SOC}/Threat Hunting & Detection Engineering"),
    (r"defender for endpoint|endpoint", f"{SOC}/Endpoint Security"),
    (r"blue team|\bsoc\b|siem|defensive|tabletop|security operations", SOC),
    (r"zero trust|segmentation", f"{ARCH}/Zero Trust & Segmentation"),
    (r"reliable systems|cybersecurity architect|cyberjutsu", f"{ARCH}/Secure System Design"),
    (r"risk|governance|compliance", f"{FOUND}/Governance, Risk & Compliance"),
    (r"devops|devsecops|supply chain", f"{APP}/DevSecOps & Supply Chain Security"),
    (r"cloud security", f"{APP}/Cloud Security"),
    (r"palo alto|firewall", f"{DEF}/Network Security"),
    (r"cybersecurity", f"{FOUND}/Security Fundamentals"),
    # AI agents
    (r"multi-agent|agentic mesh", f"{AGENT}/Multi-Agent Systems"),
    (r"harness", f"{ASE}/Harness Engineering"),
    (r"claude code|vibe coding|agentic engineering|openclaw", f"{ASE}/Vibe Coding & Agentic Engineering"),
    (r"agent memory|agent skills|skills for ai agents", f"{AGENT}/Agent Platforms & Infrastructure/Agent Memory & Skills"),
    (r"agents? on aws|agent platforms", f"{AGENT}/Agent Platforms & Infrastructure/Cloud Agent Platforms"),
    (r"agent", f"{AGENT}/Agent Foundations"),
    # large language models
    (r"prompt", f"{LLM}/Prompt Engineering"),
    (r"context engineering", f"{LLM}/Context Engineering"),
    (r"\brag\b|retrieval", f"{LLM}/Retrieval-Augmented Generation"),
    (r"serving|in production|engineer's handbook|performance engineering", f"{LLM}/LLMOps & Serving"),
    (r"ai engineering|langchain|dspy|developing apps|language model applications|models projects",
     f"{LLM}/LLM Application Development"),
    (r"vision language", f"{LLMF}/Vision-Language Models"),
    (r"small language|domain-specific", f"{LLMF}/Small & Domain-Specific Models"),
    (r"language model from scratch", f"{LLMF}/Pretraining & Fine-tuning"),
    (r"transformers", f"{LLMF}/Transformers"),
    (r"large language model|\bllms?\b|gpt|language model", LLMF),
    # business, education, machine learning
    (r"trading|fintech|quantitative finance", f"{BIZ}/FinTech & Quantitative Finance"),
    (r"project management|talent management|competency framework", f"{BIZ}/AI in Organizations"),
    (r"digital competence|higher education", f"{EDU}/Digital Competence & Education"),
    (r"natural language", f"{ML}/Natural Language Processing"),
    (r"multimodal|computer vision", f"{ML}/Computer Vision & Multimodal"),
    (r"scientific machine learning", f"{ML}/Scientific Machine Learning"),
    (r"generative ai", f"{ML}/Generative Models"),
    (r"deep learning|pytorch", f"{ML}/Deep Learning"),
    (r"machine learning|\bai\b", f"{ML}/ML Foundations"),
    # networking, systems, cloud
    (r"\b5g\b", f"{NET}/Mobile & 5G Networks"),
    (r"programmability|network automation|python networking|python for networking|security and networking",
     f"{NET}/Network Automation & Programmability"),
    (r"data center", f"{NET}/Data Center & Cloud Networking"),
    (r"network|tcp", f"{NET}/Networking Fundamentals"),
    (r"kubernetes|\bcka\b|container", f"{CLOUD}/Containers & Kubernetes"),
    (r"platform engineering", f"{CLOUD}/Platform Engineering"),
    (r"google cloud", f"{CLOUD}/Cloud Platforms/Google Cloud"),
    (r"windows server|powershell", f"{OS}/Windows Server & PowerShell"),
    (r"linux|bash", f"{OS}/Linux & Shell"),
    # software and data
    (r"data-intensive|data architecture|solutions architect|software architecture",
     f"{SWE}/Software Architecture & Design"),
    (r"scraping|web data mining", f"{DATA}/Web Scraping & Data Mining"),
    (r"data engineering|data integration|data blueprints", f"{DATA}/Data Engineering"),
    (r"communicating with data|visuali[sz]", f"{DATA}/Data Visualization & Communication"),
    (r"\bdata\b|statistic", f"{DATA}/Data Analysis & Statistics"),
    (r"asp\.net|web development", f"{SWE}/Web Development"),
    (r"cypress|testing", f"{SWE}/Software Testing"),
    (r"\brust\b", f"{SWE}/Programming Languages/Rust"),
    (r"python", f"{SWE}/Programming Languages/Python"),
]

# Old folder prefix -> field path, used when no title rule matched. Longer prefixes first.
FOLDER_RULES: list[tuple[str, str]] = sorted([
    ("HACKING", PEN),
    ("FORENSICS & CYBER CRIME", f"{DFIR}/Computer Forensics"),
    ("MALWARE", MALW),
    ("LLM", LLMF),
    ("AI\\AI AGENT", f"{AGENT}/Agent Foundations"),
    ("AI\\PROMPT", f"{LLM}/Prompt Engineering"),
    ("AI\\CONTEXT", f"{LLM}/Context Engineering"),
    ("AI\\HARNESS", f"{ASE}/Harness Engineering"),
    ("AI\\VIBECODE", f"{ASE}/Vibe Coding & Agentic Engineering"),
    ("AI", f"{ML}/ML Foundations"),
    ("SINH TRẮC HỌC", f"{DEF}/Identity, Authentication & Biometrics"),
    ("CRYPTO_BLOCKCHAIN\\CRYPTO", f"{CRY}/Cryptography Fundamentals"),
    ("CRYPTO_BLOCKCHAIN", f"{CHAIN}/Blockchain Development & DeFi"),
    ("PENTEST", f"{PEN}/Methodology & Kali Linux"),
    ("WEB\\CRAWL", f"{DATA}/Web Scraping & Data Mining"),
    ("WEB", WEB),
    ("OSINT", f"{CIP}/OSINT"),
    ("CERTIFICATE", f"{FOUND}/Certifications"),
    ("RED_BLUE TEAM\\RED TEAM", RED),
    ("_NEWS\\RED TEAM", RED),
    ("RED_BLUE TEAM", SOC),
    ("_NEWS\\BLUE TEAM", SOC),
    ("_NEWS\\NETWORK", f"{NET}/Networking Fundamentals"),
    ("NETWORK MANAGEMENT", f"{NET}/Networking Fundamentals"),
    ("_NEWS\\BUG_BOUNTY", f"{WEB}/Bug Bounty"),
    ("_NEWS\\WEB", WEB),
    ("_NEWS\\DATA", f"{DATA}/Data Analysis & Statistics"),
    ("CYBER_SECURITY", f"{FOUND}/Security Fundamentals"),
], key=lambda r: -len(r[0]))


def guess(title: str, origin: str | None) -> list[str]:
    """Up to MAX_GUESSES field paths; never two on the same branch."""
    found: list[str] = []
    lowered = title.lower()
    for pattern, path in TITLE_RULES:
        if re.search(pattern, lowered) and not any(p.startswith(path) or path.startswith(p) for p in found):
            found.append(path)
            if len(found) == MAX_GUESSES:
                break
    if not found and origin:
        folder = origin.upper()
        found = [path for prefix, path in FOLDER_RULES if folder.startswith(prefix)][:1]
    return found or [FALLBACK]


def classify_unassigned(con: sqlite3.Connection) -> int:
    """Guess fields for every book that has none."""
    with transaction(con):
        return guessMissing(con)


def guessMissing(con: sqlite3.Connection) -> int:
    """classify_unassigned() without its own transaction, for callers that already hold one."""
    ids = fields_repo.id_by_path(con)
    books = books_repo.without_fields(con)
    for book in books:
        field_ids = [ids[p.lower()] for p in guess(book["title"], book["origin"]) if p.lower() in ids]
        books_repo.set_fields(con, book["id"], field_ids, auto=True)
        if not books_repo.get(con, book["id"])["meta_by"]:
            books_repo.update(con, book["id"], meta_by="auto")
    return len(books)
