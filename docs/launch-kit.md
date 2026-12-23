# Example posts

Public repository: `QidarSarhan/maskkeep`

## Short description

Mask known sensitive value types before agents read them

## Forum title

Show HN: MaskKeep - Mask known sensitive value types before agents read them

## Short post

MaskKeep: Mask known sensitive value types before agents read them Open source, Apache-2.0. github.com/QidarSarhan/maskkeep

## English overview

When an agent reads a support export or log containing sensitive values, those values enter its context before you can remove them.

Local masking libraries cover generic PII, but regional formats and the instruction to mask before reading need explicit attention.

MaskKeep: MaskKeep gives your agent 1 standard-library script with 7 detector types and 0 runtime dependencies to mask supported values before reading a local file.

Facts: 1 standard-library script; 7 detector types; 0 runtime dependencies. Apache-2.0, open source.

github.com/QidarSarhan/maskkeep

## نبذة بالعربية

إذا قرأ الوكيل سجلًا أو ملفًا مُصدَّرًا من تذاكر الدعم وفيه قيم حساسة، فستدخل هذه القيم في سياقه قبل أن تتمكن من إزالتها.

تتعامل مكتبات التنقيح المحلية مع الأنواع الشائعة من البيانات الشخصية، وتحتاج الصيغ الإقليمية وتعليمات التنقيح قبل القراءة إلى عناية خاصة.

يوفر MaskKeep لوكيلك سكربتًا واحدًا (1) يعتمد على مكتبة Python القياسية، ويستخدم 7 أنواع من الكواشف لتنقيح القيم المدعومة قبل قراءة ملف محلي. عدد تبعيات التشغيل الإضافية 0.

نقّح القيم المدعومة قبل أن تطلب من الوكيل قراءة الملف.

github.com/QidarSarhan/maskkeep

## What you can check

- **Regional formats included**: Egyptian and Saudi IDs, Middle East IBANs, Paymob keys and Arabic-Indic digits have explicit rules.
- **Useful text stays readable**: Stable tokens replace matched values while surrounding text stays available for analysis.
- **Limits stay visible**: Skipped low-confidence findings are counted, and restoring values is a step for the human, from an optional map kept outside agent access.

## Examples and limits

[English](../README.md) · [العربية](../README.ar.md) · [Skill instructions](../skills/maskkeep/SKILL.md)
