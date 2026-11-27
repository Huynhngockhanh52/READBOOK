# 02. Cây lĩnh vực mới (tiếng Anh, 23 lĩnh vực lớn): thiết kế

Ngày: 2026-11-13. Trạng thái: **đã làm và đã chạy `--apply` trên thư viện thật lúc 23:58** (bản sao lưu: `data/management/backup/2026-11-13_235828_retaxonomy/`). Mã nguồn: `src/code/management/services/retaxonomy.py`; giải thích code ở `guide/management/lib_flow/04-linh-vuc.md`.

## 1. Mục đích

- Tên lĩnh vực đổi sang **tiếng Anh**, theo cách gọi chuẩn: ACM CCS 2012 cho tin học, CSEC2017 và NICE Framework cho an ninh mạng.
- Tách "An ninh mạng" (153/281 cuốn) và các lĩnh vực quá rộng thành **23 lĩnh vực lớn**, chia vào 5 nhóm. Mỗi nhánh (cấp 2) là một chặng học, khoảng 3–15 cuốn, để sơ đồ lộ trình học dễ đọc.
- **Dành chỗ trước** cho sách sẽ thêm sau này. LLM chỉ được chọn lĩnh vực có sẵn, nên chỗ dành sẵn giúp sách mới vào đúng nơi, không bị ép vào chỗ gần nhất.
- Làm **trước** lượt tóm tắt ~241 cuốn còn lại, để LLM xếp các cuốn đó theo cây mới.

## 2. Mục tiêu / không làm / không được xảy ra

**Mục tiêu**
- `data/management/taxonomy.txt` mới (mục 4), có dòng nhóm `[...]`.
- Lệnh chuyển một lần: `python -m app retaxonomy` (xem trước) và `--apply` (làm thật).
- 43 cuốn đã có tóm tắt chuyển theo bảng đối chiếu (mục 6), file `.md` của chúng được sửa theo.
- 238 cuốn còn lại (lĩnh vực do máy đoán, `fields_auto = 1`) được đoán lại bằng luật từ khoá mới viết theo cây mới.
- Giao diện:
  - tab nhóm theo 5 nhóm;
  - ẩn lĩnh vực chưa có sách;
  - thanh tab cuộn ngang được;
  - mỗi lĩnh vực lớn có màu và mã riêng.

**Không làm lần này** (để các lần sau)
- Không gian làm việc lộ trình học (kéo thả, nhiều lộ trình).
- Modal tham số cho công cụ, nút Dừng, ghi log ra file.
- Cho LLM "đề xuất lĩnh vực mới".
- Chạy lại tóm tắt: anh/chị tự chạy sau khi chuyển xong.

**Không được xảy ra**
- Mất tóm tắt, tag, cấp độ, ghi chú, trạng thái đọc của bất kỳ cuốn nào.
- Cuốn `by: ban` bị đổi nội dung ngoài phần lĩnh vực. Phần lĩnh vực vẫn phải dịch sang cây mới, vì lĩnh vực cũ không còn.
- Chạy `--apply` mà không có bản sao lưu.
- Sau khi chuyển vẫn còn tên lĩnh vực tiếng Việt trên giao diện.

## 3. Ràng buộc và cách đã chọn

- Hiện tại `taxonomy.seed()` chỉ **thêm** lĩnh vực, không xoá hay đổi tên. Vì vậy cần một lệnh riêng để xoá cây cũ.
- `book_fields.field_id` có `ON DELETE CASCADE`: xoá một lĩnh vực thì mất luôn liên kết giữa sách và lĩnh vực đó. Lệnh phải đọc lĩnh vực cũ của từng cuốn **trước** khi xoá.
- Lộ trình học hiện gắn với nhánh (`book_links.field_id`, `path_branches`). Nhánh thay đổi hết nên 13 lộ trình cũ phải bỏ khỏi database và tạo lại sau.
  - Lộ trình do LLM viết: file bị xoá, vẫn còn trong bản sao lưu.
  - Lộ trình admin chỉnh tay (`by: ban`): file được **giữ** ở `data/management/paths/_legacy/`, để nạp lại khi có không gian làm việc lộ trình mới.
  - Lúc chạy có đúng 1 lộ trình như vậy: "An ninh mạng/Tấn công & kiểm thử xâm nhập", 4 mũi tên, sửa lúc 23:13. Theo cây mới, 5 cuốn của nó nằm ở 4 nhánh khác nhau, nên không thể giữ nguyên trong một nhánh.
- Quy ước code của project: hàm camelCase, biến snake_case tối đa 15 ký tự. Chỉ có một `.gitignore` ở gốc. Không tự commit.

**Ba cách đã cân nhắc, anh/chị chọn cách 1:**
1. **Dựng lại cây và chuyển bằng bảng đối chiếu (đã chọn).** Sạch, không tốn quota. Phải soạn bảng cho 43 cuốn.
2. Đổi tên tại chỗ. Không hợp, vì cây đổi hình dạng quá nhiều (6 lĩnh vực lớn thành 23, có nhánh tách đôi) và dễ sót lĩnh vực cũ.
3. Dựng cây mới rồi cho LLM viết lại cả 281 cuốn. Tốn khoảng 1 giờ quota và ghi đè 40 bản tóm tắt định duyệt.

## 4. Cây lĩnh vực mới: `data/management/taxonomy.txt`

Cú pháp:
- dòng `[Tên nhóm]` mở một nhóm, áp dụng cho các lĩnh vực cấp 1 bên dưới;
- mỗi cấp thụt 2 dấu cách, tối đa 3 cấp như cũ;
- dòng bắt đầu bằng `#` là chú thích.

Nhóm chỉ dùng để hiển thị tab, **không** phải một cấp lĩnh vực.

```
[Cybersecurity]
Cybersecurity Foundations
  Security Fundamentals
  Governance, Risk & Compliance
    Risk Management
    Standards & Frameworks
    Security Audit
  Certifications
    Ethical Hacking Certifications
    Security Management Certifications
    Networking Certifications
    Cloud Certifications
  Security Awareness & Human Factors
  Careers
Offensive Security
  Penetration Testing
    Methodology & Kali Linux
    Reconnaissance & Attack Surface
    Offensive Scripting
    Active Directory Attacks
  Web Application Security
    Web App Testing
    Bug Bounty
    API Security
  Red Teaming & Adversary Emulation
    Adversary Emulation
    Purple Teaming
    C2 & Tradecraft
  Wireless & Physical Security
  Social Engineering
Malware & Reverse Engineering
  Reverse Engineering
    Binary Analysis
    Mobile App Reverse Engineering
    Firmware Analysis
  Vulnerability Research & Exploitation
    Exploit Development
    Fuzzing
  Malware Analysis
    Windows Malware
    macOS & Mobile Malware
    Ransomware
  Malware Development & Evasion
Defensive Security
  Security Operations
    SOC & SIEM
    Threat Hunting & Detection Engineering
    Endpoint Security
  Cyber Threat Intelligence
  Vulnerability Management
  Security Automation & SOAR
  Security Architecture
    Zero Trust & Segmentation
    Secure System Design
  Network Security
  Identity, Authentication & Biometrics
Application & Cloud Security
  Secure Coding
  DevSecOps & Supply Chain Security
  Cloud Security
    AWS Security
    Azure Security
    Kubernetes Security
  Mobile Application Security
Digital Forensics & Incident Response
  Incident Response
  Computer Forensics
    Windows Forensics
    Forensic Toolkits
  Memory Forensics
  Mobile Forensics
    Android Forensics
    iOS Forensics
  Network Forensics
  Cloud Forensics
  Forensics Research & Standards
Cybercrime, Intelligence & Privacy
  Cybercrime & Criminology
  Cyber Law & Regulation
  Cyber Warfare & Intelligence
  Disinformation & Influence Operations
  OSINT
  Privacy & Anonymity
    Anonymity & Tor
    Privacy Engineering & Anonymization
    Data Protection & GDPR
OT, ICS & IoT Security
  Industrial Control Systems
  IoT & Embedded Security
  Hardware Hacking & Side Channels
  Automotive & Drone Security

[Cryptography & Blockchain]
Cryptography
  Cryptography Fundamentals
  Applied Cryptography
  Cryptographic Protocols & PKI
  Cryptanalysis & Attacks
  Quantum & Post-Quantum Cryptography
Blockchain & Cryptocurrency
  Bitcoin & Lightning Network
  Ethereum & Smart Contracts
  Blockchain Development & DeFi
  Smart Contract Security

[Artificial Intelligence]
AI Security
  Security of AI Systems
    Adversarial Machine Learning
    LLM Security & Privacy
    Agentic AI Security
    Privacy-Preserving ML
  AI for Cybersecurity
    Offensive AI
    Defensive AI
  AI Governance & Safety
Machine Learning & Deep Learning
  ML Foundations
  Deep Learning
  Natural Language Processing
  Computer Vision & Multimodal
  Generative Models
  Scientific Machine Learning
  Graph Machine Learning
  Time Series & Forecasting
  Reinforcement Learning
  Explainable & Trustworthy AI
  MLOps
Large Language Models
  LLM Foundations & Architecture
    Transformers
    Pretraining & Fine-tuning
    LLM Evaluation
    Vision-Language Models
    Small & Domain-Specific Models
  LLM Application Development
  Prompt Engineering
  Context Engineering
  Retrieval-Augmented Generation
  LLMOps & Serving
AI Agents
  Agent Foundations
  Agent Platforms & Infrastructure
    Agent Memory & Skills
    Cloud Agent Platforms
  Agent Protocols & Tools
  Multi-Agent Systems
  Agent Evaluation & Observability
  AI-Assisted Software Engineering
    Harness Engineering
    Vibe Coding & Agentic Engineering

[Infrastructure & Software]
Computer Networking
  Networking Fundamentals
  Network Automation & Programmability
  Mobile & 5G Networks
  Data Center & Cloud Networking
  SDN & Network Virtualization
  Wireless Networking
Operating Systems & Administration
  Linux & Shell
  Windows Server & PowerShell
  Operating System Internals
Cloud & DevOps
  Cloud Platforms
    AWS
    Microsoft Azure
    Google Cloud
  Containers & Kubernetes
  Platform Engineering
  Infrastructure as Code
  SRE & Observability
Software Engineering
  Software Architecture & Design
  Programming Languages
    Python
    Rust
    Go
    C & C++
    C# & .NET
  Web Development
  Mobile App Development
  Software Testing
Data Science & Engineering
  Data Engineering
  Big Data & Distributed Processing
  Databases
  Data Governance & Quality
  Data Analysis & Statistics
  Data Visualization & Communication
  Web Scraping & Data Mining
Hardware & Embedded Systems
  Embedded Systems
  Drones & Robotics
  Computer Architecture
  Quantum Computing

[Foundations & Interdisciplinary]
Mathematics & Theory
  Mathematics for Machine Learning
  Probability & Statistics
  Algorithms & Data Structures
  Discrete Mathematics & Theory of Computation
Education & Research
  Research Methods & Academic Writing
  Technical Writing & Translation
  Digital Competence & Education
Technology, Business & Society
  AI in Organizations
  Project Management
  FinTech & Quantitative Finance
  Digital Transformation
  Technology Policy & Ethics

[Other]
Uncategorized
```

`Uncategorized` thay cho "Khác": luật từ khoá không khớp thì cuốn sách vào đây, và lĩnh vực này chỉ hiện khi có sách.

## 5. Cách làm

### 5.1 Database: migration v4

`ALTER TABLE fields ADD COLUMN grp TEXT`, chỉ dùng cho lĩnh vực cấp 1. `taxonomy.parse()` đọc thêm dòng `[...]`. `seed()` ghi `grp` cho lĩnh vực cấp 1, và cập nhật `grp` của lĩnh vực đã có nếu file đổi nhóm. `seed()` vẫn không xoá gì.

### 5.2 Lệnh `python -m app retaxonomy [--apply]`

Đầu vào:
- `data/management/taxonomy.txt` (cây mới);
- `data/management/taxonomy_map.txt` gồm hai phần:
  - `Old/Path -> New/Path`: đối chiếu từng lĩnh vực cũ sang lĩnh vực mới (mục 6.1);
  - `@Stem -> New/Path; New/Path; …`: chỉ định riêng cho một cuốn, ưu tiên hơn đối chiếu theo lĩnh vực (mục 6.2).

Không có `--apply` (xem trước): in ra kế hoạch, không sửa gì.
- Số lĩnh vực sẽ thêm, sẽ xoá.
- Lĩnh vực mới của từng cuốn đã có tóm tắt.
- Số cuốn sẽ được đoán lại, và phân bố theo lĩnh vực lớn.
- **Lỗi** nếu một lĩnh vực cũ đang được cuốn có tóm tắt dùng mà không có trong bảng đối chiếu, hoặc đích đối chiếu không có trong cây mới.

Có `--apply`: làm theo thứ tự sau.
1. **Sao lưu** vào `data/management/backup/<YYYY-MM-DD_HHMM>/`:
   - database, dùng SQLite backup API (an toàn cả khi đang ở chế độ WAL);
   - toàn bộ `summaries/` và `paths/`.
2. Đọc lĩnh vực hiện tại của mọi cuốn (theo thứ tự `rowid`, lĩnh vực chính đứng đầu).
3. Chạy `seed()` với cây mới.
4. Tính lĩnh vực mới cho từng cuốn **có file tóm tắt hoặc `meta_by` là `claude`/`ban`**:
   - cuốn có dòng `@Stem` thì lấy theo dòng đó;
   - cuốn khác thì đối chiếu từng lĩnh vực cũ, bỏ trùng, giữ thứ tự, tối đa 5.
5. Xoá mọi lĩnh vực không có trong cây mới. Liên kết sách–lĩnh vực cũ mất theo (cascade). Ghi `book_fields` mới với `auto = 0`.
6. Sửa phần `## Lĩnh vực` trong file `.md` của các cuốn đó, giữ nguyên mọi phần khác, kể cả dòng `by:`. Cập nhật `books.meta_hash` để lần quét sau không nạp lại.
7. Cuốn `fields_auto = 1` thì gọi `classifier.classify_unassigned()` với luật mới.
8. Xoá `book_links`, `path_branches` và các file `paths/*.md` do LLM viết (đã có bản sao lưu). File `by: ban` được chuyển vào `paths/_legacy/`.
9. In báo cáo như bản xem trước, kèm đường dẫn thư mục sao lưu.

Bước 3–8 chạy trong một transaction; phần sửa file chỉ làm sau khi transaction thành công. Lỗi giữa chừng thì database không đổi, chỉ còn bản sao lưu.

### 5.3 Luật đoán lĩnh vực: `classifier.py`

Viết lại `TITLE_RULES` và `FOLDER_RULES` theo đường dẫn tiếng Anh; `FALLBACK = "Uncategorized"`. Các ca kiểm thử bắt buộc, vì đây là những cuốn đang bị xếp sai:

| Tên sách chứa | Phải vào |
|---|---|
| Hacking Cryptography | Cryptography/Cryptanalysis & Attacks |
| Drone Development | Hardware & Embedded Systems/Drones & Robotics |
| Authorization in Action | Defensive Security/Identity, Authentication & Biometrics |
| Solutions Architect's Handbook | Software Engineering/Software Architecture & Design |
| Cybercrime…, Digital Deviance, Digital Evidence and Computer Crime | Cybercrime, Intelligence & Privacy/Cybercrime & Criminology |
| Digital Competence | Education & Research/Digital Competence & Education |
| Machine Learning for Trading | Technology, Business & Society/FinTech & Quantitative Finance |
| Media and Terrorism | Cybercrime, Intelligence & Privacy/Disinformation & Influence Operations |
| PowerShell Automation…for Cybersecurity | Defensive Security/Security Automation & SOAR |
| Digital Forensics and Cyber Crime LNICST…, ICDF2C | Digital Forensics & Incident Response/Forensics Research & Standards |

### 5.4 Giao diện

- `fieldStyle.js`: mã và màu cho 23 lĩnh vực lớn cùng `Uncategorized`. Mỗi nhóm một dải màu: an ninh mạng tông đỏ/cam, mật mã tông vàng, AI tông tím, hạ tầng tông xanh lá/xanh dương, nền tảng tông xám/xanh rêu. Màu phải đủ tương phản ở cả nền sáng và tối. Chọn màu cụ thể là việc của người làm.
- **Tab:** nhóm theo `grp`. Nhãn nhóm nhỏ làm vạch ngăn, các tab lĩnh vực nằm sau; cả hàng cuộn ngang được trên máy tính lẫn điện thoại.
- **Ẩn lĩnh vực có 0 cuốn** ở tab, chip lọc và sơ đồ Roadmap. Riêng ô chọn lĩnh vực trong **Sửa thông tin** vẫn hiện đủ để admin gán được.
- `/api/library` trả thêm `grp` cho lĩnh vực cấp 1.

### 5.5 Những chỗ khác phải sửa

- `src/instructions/book_summary.md`: không cần đổi nội dung (danh sách lĩnh vực hợp lệ được sinh lúc chạy). Chỉ cần đổi ví dụ nếu có tên tiếng Việt.
- `src/code/app/cli.py`: ví dụ trong thông báo lỗi `--branch`.
- `src/code/management/services/metadata.py`: ví dụ trong docstring.
- **Test** (`tests/management/conftest.py`, `test_metadata.py`, `test_paths.py`, `test_scanner.py`, `test_summary.py`): đổi tên lĩnh vực. Thêm test cho:
  - parse dòng nhóm;
  - `retaxonomy` xem trước và `--apply` (có sao lưu, file `.md` được sửa, cuốn `ban` giữ `by: ban`, lộ trình bị xoá);
  - lỗi khi bảng đối chiếu thiếu;
  - các ca trong mục 5.3.
- **Tài liệu:** `guide/management/guide_lib.md`, `lib_admin.md`, `lib_flow/04-linh-vuc.md`, `05-co-so-du-lieu.md` (cột `grp`, migration v4), `09`, `11`, `13`, ảnh sơ đồ `04-co-so-du-lieu.svg`, `.claude/CLAUDE.md`. Chụp lại ảnh màn hình bằng `capture-docs.mjs`; script này đang bấm tab "An ninh mạng" / "Trí tuệ nhân tạo" nên phải đổi.

## 6. Bảng đối chiếu: `data/management/taxonomy_map.txt`

### 6.1 Theo lĩnh vực (mặc định)

| Cũ | Mới |
|---|---|
| An ninh mạng | Cybersecurity Foundations/Security Fundamentals |
| …/Tấn công & kiểm thử xâm nhập | Offensive Security/Penetration Testing |
| …/…/Pentest & Kali Linux | Offensive Security/Penetration Testing/Methodology & Kali Linux |
| …/…/Bảo mật web & Bug bounty | Offensive Security/Web Application Security |
| …/…/Red team & mô phỏng đối thủ | Offensive Security/Red Teaming & Adversary Emulation |
| …/…/Dịch ngược & khai thác lỗ hổng | Malware & Reverse Engineering/Reverse Engineering |
| …/…/Kỹ nghệ xã hội | Offensive Security/Social Engineering |
| …/Phòng thủ & vận hành | Defensive Security/Security Operations |
| …/…/Blue team, SOC & giám sát | Defensive Security/Security Operations |
| …/…/Ứng cứu sự cố | Digital Forensics & Incident Response/Incident Response |
| …/…/Kiến trúc an ninh & Zero Trust | Defensive Security/Security Architecture |
| …/…/Quản trị rủi ro & tuân thủ | Cybersecurity Foundations/Governance, Risk & Compliance |
| …/…/Bảo mật đám mây & DevSecOps | Application & Cloud Security/Cloud Security |
| …/Điều tra số | Digital Forensics & Incident Response/Computer Forensics |
| …/…/Pháp y máy tính & bộ nhớ | Digital Forensics & Incident Response/Computer Forensics |
| …/…/Pháp y thiết bị di động | Digital Forensics & Incident Response/Mobile Forensics |
| …/…/Pháp y mạng | Digital Forensics & Incident Response/Network Forensics |
| …/…/Tội phạm mạng & pháp lý | Cybercrime, Intelligence & Privacy/Cybercrime & Criminology |
| …/Mã độc (và Phân tích mã độc) | Malware & Reverse Engineering/Malware Analysis |
| …/Mã độc/Phát triển & né tránh | Malware & Reverse Engineering/Malware Development & Evasion |
| …/Mã độc/Ransomware | Malware & Reverse Engineering/Malware Analysis/Ransomware |
| …/OSINT & quyền riêng tư (và OSINT & trinh sát) | Cybercrime, Intelligence & Privacy/OSINT |
| …/…/Ẩn danh & quyền riêng tư | Cybercrime, Intelligence & Privacy/Privacy & Anonymity |
| …/Sinh trắc học & xác thực | Defensive Security/Identity, Authentication & Biometrics |
| …/Tình báo & chiến tranh mạng | Cybercrime, Intelligence & Privacy/Cyber Warfare & Intelligence |
| …/Chứng chỉ & nghề nghiệp | Cybersecurity Foundations/Certifications |
| Trí tuệ nhân tạo (và Học máy & học sâu) | Machine Learning & Deep Learning/ML Foundations |
| …/Học máy & học sâu/Nền tảng học máy | Machine Learning & Deep Learning/ML Foundations |
| …/…/Học sâu | Machine Learning & Deep Learning/Deep Learning |
| …/…/Xử lý ngôn ngữ tự nhiên | Machine Learning & Deep Learning/Natural Language Processing |
| …/…/Thị giác & đa phương thức | Machine Learning & Deep Learning/Computer Vision & Multimodal |
| …/Mô hình ngôn ngữ lớn (và Kiến trúc & huấn luyện LLM) | Large Language Models/LLM Foundations & Architecture |
| …/…/Triển khai & vận hành LLM | Large Language Models/LLMOps & Serving |
| …/…/RAG & truy xuất | Large Language Models/Retrieval-Augmented Generation |
| …/…/Prompt engineering | Large Language Models/Prompt Engineering |
| …/…/Context engineering | Large Language Models/Context Engineering |
| …/AI Agent (và Xây dựng agent) | AI Agents/Agent Foundations |
| …/…/Hệ đa agent | AI Agents/Multi-Agent Systems |
| …/…/Harness & lập trình cùng AI | AI Agents/AI-Assisted Software Engineering |
| …/AI & an ninh (và Bảo mật cho AI) | AI Security/Security of AI Systems |
| …/…/AI phục vụ an ninh mạng | AI Security/AI for Cybersecurity |
| …/AI trong tổ chức & giáo dục | Technology, Business & Society/AI in Organizations |
| Mật mã & Blockchain (và Mật mã học, Nền tảng mật mã) | Cryptography/Cryptography Fundamentals |
| …/Mật mã học/Mật mã ứng dụng & lập trình | Cryptography/Applied Cryptography |
| …/Mật mã học/Lượng tử & hậu lượng tử | Cryptography/Quantum & Post-Quantum Cryptography |
| …/Blockchain & tiền mã hoá (và Ứng dụng blockchain & DeFi) | Blockchain & Cryptocurrency/Blockchain Development & DeFi |
| …/…/Bitcoin & Lightning | Blockchain & Cryptocurrency/Bitcoin & Lightning Network |
| …/…/Ethereum & hợp đồng thông minh | Blockchain & Cryptocurrency/Ethereum & Smart Contracts |
| Mạng & Hệ thống (và Mạng máy tính, Nền tảng mạng & giao thức) | Computer Networking/Networking Fundamentals |
| …/Mạng máy tính/5G & mạng di động | Computer Networking/Mobile & 5G Networks |
| …/Mạng máy tính/Tự động hoá mạng | Computer Networking/Network Automation & Programmability |
| …/Mạng máy tính/Trung tâm dữ liệu & mạng đám mây | Computer Networking/Data Center & Cloud Networking |
| …/Hệ điều hành & quản trị | Operating Systems & Administration |
| …/…/Linux & shell | Operating Systems & Administration/Linux & Shell |
| …/…/Windows Server | Operating Systems & Administration/Windows Server & PowerShell |
| …/…/Kubernetes & container | Cloud & DevOps/Containers & Kubernetes |
| …/Kiến trúc hệ thống (và Kiến trúc phần mềm & dữ liệu) | Software Engineering/Software Architecture & Design |
| …/Kiến trúc hệ thống/Platform engineering | Cloud & DevOps/Platform Engineering |
| Lập trình & Dữ liệu (và Lập trình) | Software Engineering/Programming Languages |
| …/Lập trình/Python | Software Engineering/Programming Languages/Python |
| …/Lập trình/Web & .NET | Software Engineering/Web Development |
| …/Lập trình/Kiểm thử phần mềm | Software Engineering/Software Testing |
| …/Khoa học dữ liệu (và Phân tích & trực quan hoá) | Data Science & Engineering/Data Analysis & Statistics |
| …/Khoa học dữ liệu/Thu thập dữ liệu web | Data Science & Engineering/Web Scraping & Data Mining |
| …/Khoa học dữ liệu/Kỹ thuật dữ liệu | Data Science & Engineering/Data Engineering |
| Khác | Uncategorized |

### 6.2 43 cuốn đã có tóm tắt: lĩnh vực mới

Lĩnh vực chính đứng đầu. Bảng chỉ ghi tên lĩnh vực cuối; file `taxonomy_map.txt` ghi đường dẫn đầy đủ. Cột ✱ đánh dấu cuốn có dòng `@Stem` riêng, tức kết quả khác với đối chiếu mặc định ở 6.1.

| Cuốn | Lĩnh vực mới | ✱ |
|---|---|---|
| Advanced Malware Analysis (2015) | Windows Malware; Reverse Engineering | ✱ |
| Advancements in Cybercrime Investigation and Digital Forensics (2023) | Forensics Research & Standards; Cybercrime & Criminology; Mobile Forensics; AI for Cybersecurity | ✱ |
| Adversary Emulation with MITRE ATT&CK (2024) | Adversary Emulation; Cyber Threat Intelligence; Security Operations | ✱ |
| AI Agents - The Definitive Guide (2026) | Agent Foundations; Multi-Agent Systems; LLM Foundations & Architecture | |
| AI Agents and Applications (2026) | Agent Foundations; Retrieval-Augmented Generation; Multi-Agent Systems | |
| AI Agents for Offensive Security (2026) (chưa xong) | Offensive AI; Agent Foundations; Multi-Agent Systems; Penetration Testing | ✱ |
| AI Agents in Action (2026) | Agent Foundations; Multi-Agent Systems; Prompt Engineering; Retrieval-Augmented Generation | |
| AI Agents on AWS (2026) | Cloud Agent Platforms; Multi-Agent Systems; Agent Protocols & Tools; AWS; Context Engineering | ✱ |
| AI Engineering (2024) | LLM Application Development; LLM Evaluation; LLMOps & Serving; Retrieval-Augmented Generation; Prompt Engineering | ✱ |
| AI Systems Performance Engineering (2026) | LLMOps & Serving; Computer Architecture; Data Center & Cloud Networking; Containers & Kubernetes | ✱ |
| AI-Assisted Statistics for Data Scientists (2026) | Data Analysis & Statistics; ML Foundations | |
| AI-Ready Data Blueprints (2026) | Data Engineering; Data Governance & Quality; Retrieval-Augmented Generation; LLMOps & Serving | ✱ |
| Aligning Security Operations with the MITRE ATT&CK Framework (2023) | Threat Hunting & Detection Engineering; Cyber Threat Intelligence; Governance, Risk & Compliance | ✱ |
| An Ethical Guide to Cyber Anonymity (2022) | Anonymity & Tor; OSINT | ✱ |
| An Introduction to 5G (2020) | Mobile & 5G Networks | |
| Android Forensics (2011) | Android Forensics | ✱ |
| ASP.NET Core in Action (2023) | Web Development; C# & .NET | ✱ |
| **Attack Surface Management (2025)** (`by: ban`) | Reconnaissance & Attack Surface | ✱ |
| Best Free Open Source Data Recovery Apps for Mac OS (2023) | Forensic Toolkits; Operating Systems & Administration | ✱ |
| Black Hat Bash (2024) | Offensive Scripting; Linux & Shell; Red Teaming & Adversary Emulation | ✱ |
| Blockchain for Real World Applications (2023) | Blockchain Development & DeFi; Ethereum & Smart Contracts; Identity, Authentication & Biometrics | |
| Blockchain, Crypto and DeFi (2024) | Blockchain Development & DeFi; Ethereum & Smart Contracts; Bitcoin & Lightning Network; FinTech & Quantitative Finance | ✱ |
| Build a Large Language Model from Scratch (2024) | Pretraining & Fine-tuning; Transformers; Deep Learning | ✱ |
| Building Data Integration (2025) | Data Engineering; Big Data & Distributed Processing | ✱ |
| Building Secure and Reliable Systems (2020) | Secure System Design; SRE & Observability; Incident Response; DevSecOps & Supply Chain Security | ✱ |
| CKA Study Guide (2022) | Containers & Kubernetes | |
| Cloud Native Data Center Networking (2020) | Data Center & Cloud Networking; SDN & Network Virtualization; Networking Fundamentals; Network Automation & Programmability | ✱ |
| Communicating with Data (2022) | Data Visualization & Communication | ✱ |
| Cryptography and Embedded Systems Security (2024) | Applied Cryptography; Hardware Hacking & Side Channels; IoT & Embedded Security | ✱ |
| Cryptography with Python (2024) | Applied Cryptography; Cryptography Fundamentals | |
| Cyberjutsu (2021) | Security Architecture; Security Operations; Cyber Warfare & Intelligence | |
| Defensive Security Handbook (2024) | Security Operations; Governance, Risk & Compliance; Incident Response | |
| Designing Data-Intensive Applications (2026) | Software Architecture & Design; Big Data & Distributed Processing; Databases; Data Engineering | ✱ |
| Elliptic Curve Cryptography for Developers (2025) | Applied Cryptography; Cryptography Fundamentals | |
| End-to-End Web Testing with Cypress (2021) | Software Testing; Web Development | ✱ |
| Learning modern Linux (2022) | Linux & Shell | |
| Malware Data Science (2018) | Defensive AI; Malware Analysis; ML Foundations; Data Analysis & Statistics | ✱ |
| Mastering Bitcoin (2023) | Bitcoin & Lightning Network; Applied Cryptography | |
| Open Source Intelligence Techniques (2022) | OSINT | |
| Practical Binary Analysis (2018) | Binary Analysis; Malware Analysis | ✱ |
| Real-World Bug Hunting (2019) | Bug Bounty | ✱ |
| Serious Cryptography (2024) | Cryptography Fundamentals; Applied Cryptography; Quantum & Post-Quantum Cryptography | |
| Web Data Mining with Python (2023) | Web Scraping & Data Mining; Python; Natural Language Processing | |

*Attack Surface Management* là cuốn anh/chị đã chỉnh tay (lĩnh vực cũ: Pentest & Kali Linux). Cây cũ không có chỗ cho "Reconnaissance & Attack Surface" nên tôi chuyển vào đó, và vẫn giữ `by: ban`. Muốn đổi thì sửa trong app (**Sửa thông tin**).

## 7. Anh/chị chạy thử thế nào

1. Đóng cửa sổ `KAHs_lib.bat`.
2. Trong folder `READBOOK`:
   ```
   .venv\Scripts\python -m app retaxonomy            # xem trước, không sửa gì
   .venv\Scripts\python -m app retaxonomy --apply    # làm thật, có sao lưu
   ```
3. Mở lại `KAHs_lib.bat`. Kiểm tra: 5 nhóm tab, không còn tên tiếng Việt, 43 cuốn đúng lĩnh vực như bảng 6.2.
4. Muốn quay lại: lệnh in ra thư mục sao lưu; chép `library.db`, `summaries/`, `paths/` từ đó về `data/management/`.
5. Sau đó chạy **Viết tóm tắt** cho các cuốn còn thiếu, rồi **Tạo lộ trình học**.

## 8. Để người làm tự quyết

- Mã ngắn và màu cụ thể của từng lĩnh vực lớn.
- Cách vẽ nhãn nhóm trên thanh tab, miễn là gọn, cuộn ngang được và dùng được bằng bàn phím.
- Chi tiết regex của luật từ khoá, miễn là qua các ca kiểm thử ở mục 5.3.
- Định dạng in của bản xem trước.
