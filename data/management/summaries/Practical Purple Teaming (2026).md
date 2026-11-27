---
stem: Practical Purple Teaming (2026)
by: claude
model: non-claude
date: 2026-11-20 10:45
---

# Practical Purple Teaming (2026)

## Lĩnh vực
- Offensive Security/Red Teaming & Adversary Emulation/Purple Teaming
- Defensive Security/Security Operations/Threat Hunting & Detection Engineering
- Offensive Security/Red Teaming & Adversary Emulation/Adversary Emulation

## Cấp độ
Trung cấp

## Tag
MITRE ATT&CK, Atomic Red Team, MITRE Caldera, Mythic C2, Splunk Attack Range, Sysmon, Zeek, Sigma

## Sách nói về
Đây là sách thực hành về purple teaming. Trong hình thức kiểm thử này, red team báo trước kế hoạch và làm việc trực tiếp với blue team, nhờ đó hai bên biết nhanh hơn một đòn tấn công có thành công không và có bị phát hiện không. Phần I giới thiệu các loại kiểm thử kỹ thuật và cách lập một purple team. Phần này cũng trình bày các framework MITRE ATT&CK, Cyber Kill Chain, Diamond Model, Pyramid of Pain, cùng hai phương pháp: atomic (tách chuỗi tấn công, sinh test case, micro-emulation) và theo kịch bản.

Phần II dựng lab bằng Splunk Attack Range và thu thập telemetry qua Windows Event Logs, PowerShell logging, Sysmon, Zeek, ETW và osquery, kèm quét YARA và luật Sigma. Ba chương cuối mô phỏng tấn công rồi xây phòng thủ: living off the land với Atomic Red Team, trinh sát Active Directory với MITRE Caldera, chiếm domain bằng Mythic.

## Đọc xong, bạn sẽ học được
- Hiểu purple teaming khác red teaming truyền thống ở chỗ nào, và biết cách lập purple team cũng như xác định phạm vi một bài tập.
- Biết cách ánh xạ hành vi tấn công lên MITRE ATT&CK, dùng Pyramid of Pain và Diamond Model để chọn chỗ ưu tiên phát hiện.
- Biết cách áp dụng phương pháp atomic và theo kịch bản: sinh và đánh giá test case, chọn dữ liệu cần ghi, thực thi và trình bày kết quả.
- Tự dựng được lab bằng Splunk Attack Range và thu telemetry từ Sysmon, PowerShell logging, ETW, Zeek, osquery.
- Biết cách mô phỏng tấn công bằng Atomic Red Team, Caldera, Mythic rồi viết luật phát hiện tương ứng.
- Nên biết trước: Windows và Active Directory cơ bản, khái niệm pentest, cách đọc log trên SIEM.
