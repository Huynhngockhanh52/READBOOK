// Colour and short code for each top-level field (the tabs, card stripes and badges use them).
// One colour family per tab group: Cybersecurity warm, Cryptography gold, AI violet,
// Infrastructure & Software green-blue, Foundations muted. A field not listed gets a stable colour from its name.

const STYLES = {
  // Cybersecurity
  "Cybersecurity Foundations": { code: "SEC", color: "#e5484d" },
  "Offensive Security": { code: "OFF", color: "#f76b15" },
  "Malware & Reverse Engineering": { code: "MAL", color: "#e93d82" },
  "Defensive Security": { code: "DEF", color: "#ad7f58" },
  "Application & Cloud Security": { code: "APP", color: "#d6409f" },
  "Digital Forensics & Incident Response": { code: "DFIR", color: "#e54d2e" },
  "Cybercrime, Intelligence & Privacy": { code: "INT", color: "#a18072" },
  "OT, ICS & IoT Security": { code: "OT", color: "#ce2c31" },
  // Cryptography & Blockchain
  "Cryptography": { code: "CRY", color: "#d6a01d" },
  "Blockchain & Cryptocurrency": { code: "CHAIN", color: "#c2850c" },
  // Artificial Intelligence
  "AI Security": { code: "AISEC", color: "#ab4aba" },
  "Machine Learning & Deep Learning": { code: "ML", color: "#8e4ec6" },
  "Large Language Models": { code: "LLM", color: "#6e56cf" },
  "AI Agents": { code: "AGENT", color: "#5b5bd6" },
  // Infrastructure & Software
  "Computer Networking": { code: "NET", color: "#12a594" },
  "Operating Systems & Administration": { code: "OS", color: "#29a383" },
  "Cloud & DevOps": { code: "CLOUD", color: "#0090ff" },
  "Software Engineering": { code: "SWE", color: "#3e63dd" },
  "Data Science & Engineering": { code: "DATA", color: "#00a2c7" },
  "Hardware & Embedded Systems": { code: "HW", color: "#30a46c" },
  // Foundations & Interdisciplinary
  "Mathematics & Theory": { code: "MATH", color: "#5c7c2f" },
  "Education & Research": { code: "EDU", color: "#978365" },
  "Technology, Business & Society": { code: "BIZ", color: "#5f7a8a" },
  // Other
  "Uncategorized": { code: "OTHER", color: "#8b8d98" },
};
const SPARE = ["#e93d82", "#0090ff", "#30a46c", "#f76b15", "#6e56cf"];

let custom = {};          // data/field_style.json, picked in Management › Cây lĩnh vực (wins over the table above)

/** {top field name: {code, color}} from /api/library. */
export function setFieldStyles(map) { custom = map || {}; }

export function fieldStyle(topField) {
  if (!topField) return STYLES.Uncategorized;
  const own = custom[topField.name];
  if (own) return { ...(STYLES[topField.name] || {}), ...own };
  if (STYLES[topField.name]) return STYLES[topField.name];
  let n = 0;
  for (const ch of topField.name) n = (n * 31 + ch.charCodeAt(0)) >>> 0;
  return { code: topField.name.slice(0, 4).toUpperCase(), color: SPARE[n % SPARE.length] };
}
