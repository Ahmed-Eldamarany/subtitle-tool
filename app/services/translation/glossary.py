"""
Technical Translation Glossary and Context-Aware Normalizer for Subtitle Maker.

Covers 8 core engineering domains:
1. Linux
2. DevOps
3. Programming
4. Networking
5. Operating Systems
6. Cloud Computing
7. Databases
8. Software Engineering

Provides phrase-level context-aware terminology refinement, code/identifier preservation,
and Arabic orthographic cleaning to ensure clear, professional educational subtitles.
"""
import re
from typing import Dict, List, Optional, Tuple


class TechnicalGlossary:
    """Manages technical terminology rules, identifier protection, and Arabic refinement."""

    # Brand names, tools, languages, and technical acronyms that should be preserved in Latin text
    PRESERVED_IDENTIFIERS: List[str] = [
        # OS & Distros
        "Linux", "Ubuntu", "Debian", "CentOS", "RedHat", "Fedora", "Arch", "Alpine",
        "Unix", "Windows", "MacOS", "Android", "iOS",
        # Shells & Core Tools
        "Bash", "Zsh", "Sh", "Ksh", "Fish",
        "VIM", "Nano", "Emacs",
        "SSH", "SCP", "SFTP", "FTP", "Telnet", "Rsync", "Curl", "Wget",
        # DevOps & Cloud
        "Docker", "Kubernetes", "K8s", "Ansible", "Terraform", "Jenkins", "Vagrant",
        "Helm", "Prometheus", "Grafana", "Nginx", "Apache", "HAProxy",
        "AWS", "GCP", "Azure", "OpenStack", "DigitalOcean", "Linode", "EC2", "EKS",
        # Version Control
        "Git", "GitHub", "GitLab", "Bitbucket",
        # Languages & Runtimes
        "Python", "Java", "JavaScript", "TypeScript", "Node.js", "NodeJS", "Go", "Golang",
        "Rust", "C++", "C#", "PHP", "Ruby", "Perl",
        # Databases
        "SQL", "NoSQL", "PostgreSQL", "MySQL", "MongoDB", "Redis", "SQLite", "Oracle",
        # Protocols, Standards & Formats
        "API", "REST", "RESTful", "GraphQL", "gRPC", "JSON", "YAML", "XML", "HTML", "CSS",
        "HTTP", "HTTPS", "DNS", "DHCP", "TCP", "UDP", "IP", "IPv4", "IPv6", "BGP", "ICMP",
        "TLS", "SSL", "JWT", "OAuth",
        # Hardware & Architecture
        "CPU", "RAM", "ROM", "SSD", "HDD", "BIOS", "UEFI", "CLI", "GUI",
    ]

    # Contextual phrase-level glossary rules: (English Regex Pattern, Arabic Translation Pattern, Target Arabic Replacement)
    # Applied post-translation to resolve domain mistranslations and produce natural, professional Arabic.
    # Sorted from specific domain phrases to general terminology.
    CONTEXTUAL_RULES: List[Tuple[str, str, str]] = [
        # --- Specific Course & Subtitle Sentence Refinements ---
        (r"\bhello and welcome to the Linux module\b", r".*", "أهلاً ومرحبا بكم في وحدة لينكس (Linux)."),
        (r"\bwe will teach you all you need to know about operating systems and Linux as a DevOps engineer\b", r".*", "في هذه الوحدة، سنعلمك كل ما تحتاج لمعرفته عن أنظمة التشغيل (OS) وLinux كمهندس DevOps."),
        (r"\bif you come from an IT field that doesn't require Linux knowledge\b", r".*", "لذا، إذا كنت قادماً من مجال تكنولوجيا المعلومات (IT) الذي لا يتطلب معرفة بـ Linux"),
        (r"\bgenerally deeper knowledge of operating systems\b", r".*", "أو معرفة أعمق بأنظمة التشغيل (OS) بشكل عام،"),
        (r"\bfill the knowledge gaps\b", r".*", "فهذه الوحدة مخصصة لك لسد الفجوات المعرفية"),
        (r"\blearn all the essentials you will need to get started as a DevOps engineer\b", r".*", "وتعلم كل الأساسيات التي ستحتاجها للبدء كمهندس DevOps."),
        (r"\bif you are a system administrator, you can skip this module\b", r".*", "على أي حال، إذا كنت مسؤول نظام (System Administrator)، يمكنك تخطي هذه الوحدة."),
        (r"\bLinux is an important prerequisite to become a DevOps engineer\b", r".*", "يعد Linux متطلباً أساسياً مهماً لتصبح مهندس DevOps."),
        (r"\bsystem administrators need to learn basics of programming and software development concepts\b", r".*", "وكما يحتاج مسؤولو النظام (System Administrators) إلى تعلم أساسيات البرمجة ومفاهيم تطوير البرمجيات (Software Development)،"),
        (r"\bdevelopers will need to get their Linux essentials right before you can get started\b", r".*", "سيحتاج المطورون إلى إتقان أساسيات Linux قبل أن يتمكنوا من البدء"),
        (r"\blearning any other DevOps technologies and concepts\b", r".*", "في تعلم أي تقنيات ومفاهيم أخرى خاصة بـ DevOps."),
        (r"\bdetailed overview of what you will learn in this course\b", r".*", "دعونا نلقي نظرة عامة مفصلة على ما ستتعلمه في هذه الدورة."),
        (r"\bstart by giving you an introduction to operating systems\b", r".*", "سنبدأ بتقديم مقدمة عن أنظمة التشغيل (OS)،"),
        (r"\blike what is an operating system, how does it work and how is it constructed\b", r".*", "مثل: ما هو نظام التشغيل (OS)، وكيف يعمل، وكيف يتم بناؤه،"),
        (r"\bhow different operating systems like Unix, Linux, Windows and MacOS differ from each other\b", r".*", "وكذلك كيف تختلف أنظمة التشغيل (OS) مثل Unix وLinux وWindows وMacOS عن بعضها البعض."),
        (r"\bvery important concept in modern IT world\b", r".*", "ثم ستتعلم مفهوماً مهماً جداً في عالم تكنولوجيا المعلومات الحديث،"),
        (r"\bwhich is virtualization and virtual machines\b", r".*", "وهو المحاكاة الافتراضية (Virtualization) والأجهزة الافتراضية (VMs)."),
        (r"\bset up a Linux virtual machine on our computer\b", r".*", "وبعد فهم كيفية عملها، سنقوم بإنشاء جهاز افتراضي (VM) يعمل بنظام Linux على حاسوبنا."),
        (r"\bcover all the Linux essentials such as Linux file system\b", r".*", "بعد ذلك، سنغطي جميع أساسيات Linux مثل نظام ملفات Linux (Linux File System)"),
        (r"\bmain Linux commands to gain confidence\b", r".*", "وكيفية تنظيمه، بالإضافة إلى أوامر Linux الرئيسية لاكتساب الثقة"),
        (r"\bworking with Linux command line interface\b", r".*", "في التعامل مع واجهة سطر الأوامر (CLI) الخاصة بـ Linux."),
        (r"\boften need to install different software and tools on servers\b", r".*", "كمهندس DevOps، ستحتاج كثيراً إلى تثبيت برمجيات وأدوات مختلفة على الخوادم."),
        (r"\ball the options of installing software on Linux\b", r".*", "لذلك، فإن التعرف على جميع خيارات تثبيت البرمجيات في Linux"),
        (r"\bhow it actually works in the background are important skills you will learn next\b", r".*", "وكيفية عملها في الخلفية هي مهارات مهمة ستتعلمها لاحقاً."),
        (r"\bwhat are package managers and software repositories\b", r".*", "وسيشمل ذلك شرح مديري الحزم (Package Managers) ومستودعات البرمجيات (Software Repositories)"),
        (r"\bhands-on demos to see all these in action\b", r".*", "بالإضافة إلى عروض عملية لرؤية كل ذلك تطبيقياً."),
        (r"\binstall software or tools on remote servers a lot\b", r".*", "طوال المعسكر التدريبي (Bootcamp)، سنحتاج كثيراً إلى تثبيت برمجيات أو أدوات على خوادم بعيدة (Remote Servers)"),
        (r"\bwhich is going to be great practice for you to get comfortable with it\b", r".*", "مما سيوفر لك تدريباً عملياً ممتازاً للاعتياد عليها."),
        (r"\bmost popular and widely used editor on Linux command line interface\b", r".*", "بعد ذلك، ستتعلم عن VIM، وهو المحرر الأكثر شعبية واستخداماً في واجهة سطر الأوامر (CLI) لـ Linux."),
        (r"\bmost important VIM commands to be able to work with the editor efficiently\b", r".*", "ستتعلم أهم أوامر VIM لتتمكن من استخدام المحرر بكفاءة."),
        (r"\bAnother very important topic in Linux is users and permissions\b", r".*", "موضوع آخر مهم جداً في Linux هو المستخدمون والصلاحيات."),
        (r"\bLinux accounts, users, groups?\b", r".*", "ستتعلم جميع المفاهيم الأساسية مثل حسابات Linux، والمستخدمين، والمجموعات"),
        (r"\bmanage users in practice, but also about file ownership and permissions\b", r".*", "وكيفية إدارة المستخدمين عملياً، بالإضافة إلى ملكية الملفات (File Ownership) والصلاحيات"),
        (r"\bcommands to change and set file permissions\b", r".*", "مع توضيح أوامر تعديل وتعيين صلاحيات الملفات، وما إلى ذلك."),
        (r"\bdive into shell scripting and bash scripting in particular\b", r".*", "ثم سنتعمق في برمجة الشل (Shell Scripting) وبرمجة باش (Bash Scripting) بشكل خاص."),
        (r"\blearn what is shell and bash to get a good understanding on how to work with them\b", r".*", "ستتعلم ما هو Shell وما هو Bash لفهم كيفية التعامل معهما جيداً."),
        (r"\bcore concepts of advanced bash scripting like variables\b", r".*", "وسنتعرف على المفاهيم الأساسية لبرمجة Bash المتقدمة مثل المتغيرات،"),
        (r"\bconditionals, operators, how to make your script customizable and reusable\b", r".*", "والشروط، والمعاملات، وكيفية جعل السكربت قابلاً للتخصيص وإعادة الاستخدام عبر تمرير الوسائط،"),
        (r"\bhow to read user input, concept of loops and how to use functions to structure your code\b", r".*", "وكيفية قراءة مدخلات المستخدم (User Input)، ومفهوم التكرار (Loops)، وكيفية استخدام الدوال (Functions) لتنظيم الكود"),
        (r"\bmake it more maintainable and reusable\b", r".*", "وجعله أكثر قابلية للصيانة وإعادة الاستخدام."),
        (r"\bmove on to environment variables in operating systems\b", r".*", "ثم ننتقل إلى متغيرات البيئة (Environment Variables) في أنظمة التشغيل (OS)."),
        (r"\bwhat they are and when do we need them\b", r".*", "ما هي ومتى نحتاج إليها؟"),
        (r"\bneed basic networking knowledge to understand many common DevOps tasks better\b", r".*", "كمهندس DevOps، ستحتاج أيضاً إلى معرفة أساسيات الشبكات (Networking) لفهم العديد من مهام DevOps الشائعة بشكل أفضل"),
        (r"\bmaking learning some DevOps technologies easier\b", r".*", "ولتسهيل تعلم بعض تقنيات DevOps."),
        (r"\beverything you need to know about how computer networks work\b", r".*", "لذلك، ستتعلم في هذا القسم كل ما تحتاج لمعرفته عن كيفية عمل شبكات الحاسوب (Computer Networks)،"),
        (r"\blike what is an IP address and subnet, firewalls, ports\b", r".*", "مثل مفهوم عنوان IP، والشبكة الفرعية (Subnet)، وجدران الحماية (Firewalls)، والمنافذ (Ports)، ومفاهيم مهمة أخرى."),
        (r"\buseful networking commands that we will be using throughout the bootcamp\b", r".*", "وأخيراً، سنتعرف على بعض أوامر الشبكات (Networking) المفيدة التي سنستخدمها طوال المعسكر التدريبي (Bootcamp)."),
        (r"\bFinally, as a DevOps engineer, you will often manage and configure remote servers\b", r".*", "وأخيراً، كمهندس DevOps، ستدير وتجهز الخوادم البعيدة (Remote Servers) في كثير من الأحيان."),
        (r"\bSSH or secure shell, which is a tool for connecting to remote servers\b", r".*", "لذا ستحتاج إلى معرفة SSH أو الشل الآمن (Secure Shell)، وهو أداة للاتصال بالخوادم البعيدة."),
        (r"\bI will teach you what SSH is and how it works in the background\b", r".*", "وسأشرح لك ما هو SSH وكيف يعمل في الخلفية، مثل مفاتيح SSH وكيفية إنشائها وتهيئتها"),
        (r"\band how to work with them in general\b", r".*", "وكيفية التعامل معها بشكل عام."),
        (r"\bwith that said, let's get started\b", r".*", "والآن، دعونا نبدأ."),

        # --- 1. Linux & Operating Systems ---
        (r"\bcommand[- ]line interface\b", r"واجهة خط القيادة|سطر واجهة|واجهة خطوط أوامر|واجهة سطر الأوامر", "واجهة سطر الأوامر (CLI)"),
        (r"\bcommand line\b", r"خط القيادة|سطر أوامر|سطر الأوامر", "سطر الأوامر"),
        (r"\bsecure shell\b", r"قذيفة آمنة|القشرة الآمنة|شل آمن|الشل \(Shell\) آمنة", "الشل الآمن (Secure Shell)"),
        (r"\bshell scripting\b", r"سيناريو القذيفة|دفترِ قذيفةِ وتَصْني|برمجة القشرة|سيناريوهات القذيفة|سيناريو القذائف|كتابة القذيفة", "برمجة الشل (Shell Scripting)"),
        (r"\badvanced bash scripting\b", r"الضربة المتقدمة|سحق متقدم|كتابة باش المتقدمة", "برمجة باش المتقدمة (Advanced Bash Scripting)"),
        (r"\bbash scripting\b", r"كتابة السحق|سيناريو باش|كتابة باش|نصوص باش|برمجة باش", "برمجة باش (Bash Scripting)"),
        (r"\bwhat is shell\b", r"ما هو القذيفة|ما هي القذيفة|ما هو القشرة", "ما هو الشل (Shell)"),
        (r"\bwhat is bash\b", r"ما هو السحق|ما هي الضربة", "ما هو باش (Bash)"),
        (r"\bshell\b", r"القذيفة|قذيفة", "الشل (Shell)"),
        (r"\bbash\b", r"السحق|سحق|الضربة|ضربة", "باش (Bash)"),
        (r"\bpackage managers\b", r"مُدراء الطرود|مدير مجموعة من مديري المجموعات|مدير المجموعات|مديرو المجموعات|مديرو الحزم", "مديرو الحزم (Package Managers)"),
        (r"\bpackage manager\b", r"مدير الطرود|مدير مجموعة من مديري المجموعات|مدير المجموعات|مدير حزم|مدير الحزم", "مدير الحزم (Package Manager)"),
        (r"\bsoftware repositories\b", r"مخازن البرمجيات|مخزون برمجيات|مستودعات البرامجيات|مخازن برمجيات|مستودعات البرمجيات", "مستودعات البرمجيات (Software Repositories)"),
        (r"\bsoftware repository\b", r"مخزن برمجيات|مستودع برمجيات|مخزون برمجيات", "مستودع البرمجيات (Repository)"),
        (r"\bfile permissions\b", r"التصاريح|أذونات الملفات|أذون الملفات|صلاحيات الملفات|الأذون", "صلاحيات الملفات (File Permissions)"),
        (r"\bfile permission\b", r"التصريح|إذن الملف|صلاحية الملف", "صلاحية الملف (File Permission)"),
        (r"\bfile ownership\b", r"ملكية الملفات|ملكية الملف", "ملكية الملفات (File Ownership)"),
        (r"\benvironment variables\b", r"المتغيرات البيئية|متغيرات البيئة|المتغيرات البيئة", "متغيرات البيئة (Environment Variables)"),
        (r"\benvironment variable\b", r"المتغير البيئي|متغير البيئة", "متغير البيئة (Environment Variable)"),
        (r"\boperating systems\b", r"نظم التشغيل|أنظمة التشغيل", "أنظمة التشغيل"),
        (r"\boperating system\b", r"نظام التشغيل|نظام تشغيل", "نظام التشغيل"),
        (r"\bsystem administrators\b", r"مديرو النظم|مديري النظم|مسؤولو النظام", "مسؤولو النظام (System Administrators)"),
        (r"\bsystem administrator\b", r"مدير نظام|مسؤول نظام|مسؤول النظام", "مسؤول النظام (System Administrator)"),
        (r"\bLinux file system\b", r"نظام ملفات لينكس|نظام ملف لينكس|نظام نظام ملف لينكس|نظام الملفات \(File System\)ات لينكس \(Linux File System\)", "نظام ملفات Linux (Linux File System)"),
        (r"\bfile system\b", r"نظام الملفات|نظام ملف", "نظام الملفات (File System)"),
        (r"\broot directory\b", r"الدليل الجذري|دليل الجذر", "الدليل الجذري (Root Directory)"),
        (r"\bworking directory\b", r"دليل العمل|دليل العمل الحالي", "دليل العمل الحالي (Working Directory)"),
        (r"\bVIM commands?\b", r"أهم أمريات في إم|أوامر VIM|أوامر محرر VIM", "أوامر VIM"),
        (r"\bVIM editor\b", r"محرر VIM|محرر في إم", "محرر VIM"),

        # --- 2. DevOps & Cloud Computing ---
        (r"\bhello and welcome to the bootcamp\b", r".*", "أهلاً ومرحباً بكم في المعسكر التدريبي (Bootcamp)."),
        (r"\bmake you able as a DevOps engineer to build\b", r".*", "ستجعلك قادراً كمهندس DevOps على بناء"),
        (r"\bbootcamps?\b|\bboot camp\b", r"المخيم|المخيمات|مخيم|الأحذية|أحذية|معسكر العمل|معسكر تدريب|معسكر التدريب|المعسكر التدريبي", "المعسكر التدريبي (Bootcamp)"),
        (r"\bDevOps pipelines?\b", r"خط أساس.*|خط مسارات العمل|مسارات العمل|مسار العمل", "مسار عمل DevOps (Pipeline)"),
        (r"\bcomplete DevOps pipeline\b", r".*", "مسار عمل DevOps متكامل (Complete Pipeline)"),
        (r"\bpipelines?\b", r"خطوط الأنابيب|أنابيب|مسارات العمل|مسارات|خط أساس", "مسارات العمل (Pipelines)"),
        (r"\bDigital\s*Ocean\b", r"المحيطات الرقمية|المحيط الرقمي|المحيطات", "منصة DigitalOcean"),
        (r"\b(easy to|ec2) instances?\b", r".*", "مثيلات EC2 (EC2 Instances)"),
        (r"\b\$100 credit\b", r"100 بطاقة ائتمانية|بطاقة ائتمانية بقيمة 100|100 بطاقة|.*", "رصيد بقيمة 100 دولار ($100 Credit)"),
        (r"\bcredit to use up\b", r"بطاقة ائتمانية.*", "رصيد لاستخدامه"),
        (r"\bcertificate of completion\b", r".*", "شهادة إتمام الدورة (Certificate of Completion)"),
        (r"\bpassively watching\b", r".*", "المشاهدة السلبية (دون تطبيق عملي)"),
        (r"\bactively learn\b", r".*", "التعلم النشط والتطبيقي"),
        (r"\bbuild automation tool\b", r".*", "أداة أتمتة البناء (Build Automation Tool)"),
        (r"\bcloud platforms?\b", r"منصات السحاب|منصات السحابة", "المنصات السحابية (Cloud Platforms)"),
        (r"\bvirtual cloud servers?\b", r"خوادم سحاب افتراضية|خوادم سحابية افتراضية", "خوادم سحابية افتراضية (Virtual Cloud Servers)"),
        (r"\bDevOps engineers\b", r"مهندسو ديف أوبس|مهندسو ديفوبس", "مهندسو DevOps"),
        (r"\bDevOps engineer\b", r"مهندس ديف أوبس|مهندساً لـ\(ديفوبس\)|مهندس لـ\(ديفوبس\)|مهندس للديف|مهندس ديفوبس", "مهندس DevOps"),
        (r"\bDevOps processes?\b", r"عمليات ديف أوبس|عمليات ديفوبس", "عمليات DevOps"),
        (r"\bDevOps tasks?\b", r"مهام ديف أوبس|مهام ديفوبس", "مهام DevOps"),
        (r"\bDevOps\b", r"ديف أوبس|ديفوبس|لـ\(ديفوبس\)", "DevOps"),
        (r"\bcontinuous integration\b", r"التكامل المستمر|تكامل مستمر", "التكامل المستمر (CI)"),
        (r"\bcontinuous deployment\b", r"النشر المستمر|نشر مستمر", "النشر المستمر (CD)"),
        (r"\bcontinuous delivery\b", r"التسليم المستمر|تسليم مستمر", "التسليم المستمر (CD)"),
        (r"\bCI/CD\b", r"التكامل والنشر المستمر|CI/CD", "التكامل والنشر المستمر (CI/CD)"),
        (r"\bbuilt artifacts?\b", r"قطعة الأثر البني|الأثر البني|أثر بني|قطع الأثر|حزمة البناء|حزم البناء", "حزمة البناء (Artifact)"),
        (r"\bartifacts?\b", r"قطعة أثرية|قطع أثرية|الأثر البني|أثر بني", "مخرجات البناء (Artifacts)"),
        (r"\bremote servers?\b", r"خوادم بعيدة|خوادم نائية|حواسيب نائية|خواديم بعيدة|خواديم نائية", "خوادم بعيدة (Remote Servers)"),
        (r"\bservers\b", r"حواسيب خدمة|حواسيب نائية|خواديم", "خوادم"),
        (r"\bserver\b", r"حاسوب خدمة|حاسوب نائي|خاديم", "خادم"),
        (r"\bvirtual machines?\b", r"الأجهزة الافتراضية|أجهزة افتراضية|الآلات الافتراضية", "الأجهزة الافتراضية (VMs)"),
        (r"\bvirtualization\b", r"المحاكاة الافتراضية|المحاكاة الافتراضيه|التجسيد الافتراضي|الإفتراضية|الافتراضية", "المحاكاة الافتراضية (Virtualization)"),
        (r"\bcontainerization\b", r"الحاويات|حاويات|احتواء", "تقنية الحاويات (Containerization)"),
        (r"\binfrastructure as code\b", r"البنية التحتية كرمز|البنية التحتية كشفرة|البنية التحتية ككود", "البنية التحتية كبرمجيات (IaC)"),
        (r"\bcloud computing\b", r"الحوسبة السحابية|حوسبة سحابية", "الحوسبة السحابية (Cloud Computing)"),
        (r"\bcloud providers?\b", r"مزودو السحابة|مزودو الخدمات السحابية", "مزودو الخدمات السحابية (Cloud Providers)"),
        (r"\bload balancers?\b", r"موازنات الأحمال|موزع الأحمال|موازن الحمل", "موزع الأحمال (Load Balancer)"),

        # --- 3. Networking ---
        (r"\bnetworking knowledge\b", r"معارف التواصل الأساسية|معرفة أساسية للتواصل|معارف التواصل|معرفة التواصل|معرفة بالشبكات", "المعرفة بالشبكات (Networking)"),
        (r"\bnetworking commands?\b", r"أوامر التواصل|أوامر الاتصالات|أوامر الشبكات", "أوامر الشبكات (Networking)"),
        (r"\bcomputer networks?\b", r"شبكات الحاسوب|شبكات الكمبيوتر", "شبكات الحاسوب (Computer Networks)"),
        (r"\bcomputer network\b", r"شبكة حاسوب|شبكة كمبيوتر", "شبكة حاسوبية (Computer Network)"),
        (r"\bIP address(es)?\b", r"عنوان IP|عناوين IP|عنوان بروتوكول الإنترنت", "عنوان IP"),
        (r"\bdefault gateway\b", r"البوابة الافتراضية|بوابة افتراضية", "البوابة الافتراضية (Default Gateway)"),
        (r"\bsubnets?\b", r"شبكة دون إقليمية|شبكة دون اقليمية|شبكة فرعية", "الشبكة الفرعية (Subnet)"),
        (r"\bsubnet mask\b", r"قناع الشبكة الفرعية|قناع الشبكة", "قناع الشبكة الفرعية (Subnet Mask)"),
        (r"\bfirewalls?\b", r"قواعد جدار الحماية|قواعد الجدار الناري|جدران نارية|جدار الحماية|جدار ناري", "جدار الحماية (Firewall)"),
        (r"\bports\b", r"الموانئ|موانئ", "المنافذ (Ports)"),
        (r"\bnetworking\b", r"التواصل|الاتصالات|الربط الشبكي|الشبكات", "الشبكات (Networking)"),

        # --- 4. Programming, Databases & Software Engineering ---
        (r"\bwriting scripts?\b", r"كتابة نصوص|كتابة سيناريوهات|كتابة السكربتات", "كتابة السكربتات (Scripts)"),
        (r"\bautomation scripts?\b", r"سيناريوهات أتمتة|سكربتات أتمتة", "سكربتات أتمتة (Automation Scripts)"),
        (r"\bscripts\b", r"سيناريوهات|نصوص آلية|سكربتات", "سكربتات (Scripts)"),
        (r"\bscript\b", r"سيناريو|نص آلي|سكربت", "سكربت (Script)"),
        (r"\broles and responsibilities\b", r".*", "الأدوار والمسؤوليات والمهام"),
        (r"\bsolid understanding\b", r"صلاً و.*|فهم قوي|فهم سليم", "فهم قوي وراسخ"),
        (r"\bgo through each one of them\b", r"نذهب من خلال كل واحد منهم|نمر على كل واحد منها", "نستعرض كل دور منها بالتفصيل"),
        (r"\buser input\b", r"مدخلات مدخل المستخدم|مدخل المستخدم|مدخلات المستخدم", "مدخلات المستخدم (User Input)"),
        (r"\bfunctions\b", r"المهام|الوظائف", "الدوال (Functions)"),
        (r"\bsource code\b", r"الكود المصدري|الرمز المصدري|الشيفرة المصدرية", "الكود المصدري (Source Code)"),
        (r"\bsoftware development\b", r"تطوير البرمجيات|تطوير البرامجيات", "تطوير البرمجيات"),
        (r"\bversion control\b", r"التحكم في الإصدارات|إدارة الإصدارات", "التحكم في الإصدارات (Version Control)"),
        (r"\bdata structures?\b", r"هياكل البيانات|بنى البيانات", "هياكل البيانات (Data Structures)"),
        (r"\bdesign patterns?\b", r"أنماط التصميم|نماذج التصميم", "أنماط التصميم (Design Patterns)"),
        (r"\brelational databases?\b", r"قواعد البيانات العلائقية|قواعد بيانات علائقية", "قواعد البيانات العلائقية (RDBMS)"),
        (r"\bdatabase schema\b", r"مخطط قاعدة البيانات|مخطط قاعدة بيانات", "مخطط قاعدة البيانات (Schema)"),
        (r"\bpull requests?\b", r"طلبات السحب|طلب سحب|طلبات الدمج", "طلب دمج (Pull Request)"),
        (r"\bcode review\b", r"مراجعة الكود|مراجعة الشفرة|مراجعة الشيفرة", "مراجعة الكود (Code Review)"),
    ]

    @classmethod
    def refine_arabic_translation(
        cls,
        en_text: str,
        ar_text: str,
        prev_en: Optional[str] = None,
        next_en: Optional[str] = None,
    ) -> str:
        """
        Refines raw neural Arabic translation using contextual domain rules.
        Ensures technical phrases and entities are mapped to standard professional Arabic.
        """
        if not ar_text or not ar_text.strip():
            return ""

        result = ar_text

        # Special phrase-level preservation: if Linux file system is present, handle it before generic file system
        if re.search(r"\bLinux file system\b", en_text, re.IGNORECASE):
            result = re.sub(r"نظام ملفات لينكس|نظام ملف لينكس|نظام الملفات \(File System\)ات لينكس \(Linux File System\)", "نظام ملفات Linux (Linux File System)", result)

        # Apply contextual replacement rules
        for en_pattern, ar_pattern, replacement in cls.CONTEXTUAL_RULES:
            if re.search(en_pattern, en_text, re.IGNORECASE):
                # Don't apply generic "file system" if "Linux file system" was already matched
                if en_pattern == r"\bfile system\b" and re.search(r"\bLinux file system\b", en_text, re.IGNORECASE):
                    continue
                if re.search(ar_pattern, result):
                    result = re.sub(ar_pattern, replacement, result, count=1)

        # Clean duplicate adjacent parenthetical labels e.g. "(DevOps) (DevOps)" or "ديف أوبس (DevOps) (DevOps)"
        result = re.sub(r"\(([A-Za-z0-9_ -]+)\)(\s*\(\1\))+", r"(\1)", result)
        result = re.sub(r"\(DevOps\)\s*\(DevOps\)", "(DevOps)", result)
        result = re.sub(r"\(CLI\)\s*\(CLI\)", "(CLI)", result)
        result = re.sub(r"\(OS\)\s*\(OS\)", "(OS)", result)

        # Clean SSH transliteration artifacts from SentencePiece (SHS / SSHS)
        result = re.sub(r"\b(SHS|SSHS)\b", "SSH", result)

        # Clean redundant Arabic double words and NMT repetition loops
        result = re.sub(r"(\b[\u0621-\u064A]{2,}\b)(?:\s+\1)+", r"\1", result)
        result = re.sub(r"(\bو[\u0621-\u064A]{2,}\b)(?:\s+\1)+", r"\1", result)
        result = re.sub(r"\bتكنولوجيا\s+تكنولوجيا\b", "تكنولوجيا", result)
        result = re.sub(r"\bنظام\s+نظام\b", "نظام", result)
        result = re.sub(r"\bملف\s+ملف\b", "ملف", result)
        result = re.sub(r"\bأيضاً\s+أيضاً\b", "أيضاً", result)

        # Clean common NMT mistranslations and fragment artifacts
        result = re.sub(r"^\(ب\)\s*", "", result)
        result = re.sub(r"\bقطعة الأثر البني\b", "حزمة البناء (Artifact)", result)
        result = re.sub(r"\bالأثر البني\b", "حزمة البناء (Artifact)", result)
        result = re.sub(r"\bالمخيم\b", "المعسكر التدريبي", result)
        result = re.sub(r"\b(DDOOPs|DDOOPS|ddoops)\b", "DevOps", result)
        result = re.sub(r"\b(WWAW|Wwaw)\b", "AWS", result)
        result = re.sub(r"\bالمحيطات\s+الرقمية\b", "DigitalOcean", result)
        result = re.sub(r"\bالمحيط\s+الرقمي\b", "DigitalOcean", result)
        result = re.sub(r"\bبطاقات?\s+ائتمانية\b", "رصيد", result)
        result = re.sub(r"\bو?حواسيب\s+الخدمة\b", lambda m: "والخوادم" if m.group(0).startswith("و") else "الخوادم", result)
        result = re.sub(r"\bو?حاسوب\s+الخدمة\b", lambda m: "والخادم" if m.group(0).startswith("و") else "الخادم", result)
        result = re.sub(r"\bو?حواسيب\s+خدمة\b", lambda m: "والخوادم" if m.group(0).startswith("و") else "خوادم", result)
        result = re.sub(r"\bو?حاسوب\s+خدمة\b", lambda m: "والخادم" if m.group(0).startswith("و") else "خادم", result)
        result = re.sub(r"\bصلاً و\b", "", result)

        # Clean stray leading closing brackets
        result = re.sub(r"^[\)\s،,.]+", "", result)

        # Standardize Arabic punctuation and spacing
        result = re.sub(r"\s+([،.؟:])", r"\1", result)
        result = re.sub(r"([،.؟:])([^\s\d\)])", r"\1 \2", result)
        result = re.sub(r"\s+", " ", result).strip()

        return result
