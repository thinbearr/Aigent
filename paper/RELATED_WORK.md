# Related work: sources actually opened (read 2026-12-17; extended the same day to 30 sources)

Rules: only sources opened are cited; no number or quote is invented; "could not read" is stated. Depth: abstract or landing page unless noted, so summaries are limited to what those pages state. The search was targeted, not a systematic review. Nothing here supports "novel", "best" or "state of the art".

| Ref | Source | Read | Used for |
|---|---|---|---|
| alahmadi22 | Alahmadi, Axon, Martinovic. 99% False Positives: A Qualitative Study of SOC Analysts' Perspectives on Security Alarms. USENIX Security 2022, pp. 2783-2800. https://www.usenix.org/conference/usenixsecurity22/presentation/alahmadi | page | most false positives are benign triggers; five alarm properties |
| arp22 | Arp et al. Dos and Don'ts of Machine Learning in Computer Security. USENIX Security 2022; arXiv:2010.09470 | abstract page | evaluation pitfalls (30 papers surveyed) |
| shin20 | Shin, Lee, Yun, Kim. HAI 1.0: HIL-based Augmented ICS Security Dataset. USENIX CSET 2020. https://www.usenix.org/conference/cset20/presentation/shin | page | process data testbed, no tickets |
| tsegai26a | Tsegai, Gao. Benchmarking LLM Agents for SOC Alert Triage: Performance and Failure Modes. arXiv:2612.08243 (NeurIPS 2026 workshop) | abstract page | Alert-Bench; self-revision ranks last in 5 of 6 pairs |
| tsegai26b | Tsegai, Kantchelian, Yao, Gao. From Investigation Failures to Reliable SOC Agents. arXiv:2610.10608 (preprint) | abstract page | every approach missed >= 40.4% of attack alerts; challenge + judge cut FN to 3.1% |
| wei25 | Wei et al. CORTEX: Collaborative LLM Agents for High-Stakes Alert Triage. arXiv:2510.00311 | abstract page | multi-agent triage; no numbers in the abstract |
| nist82 | Stouffer et al. NIST SP 800-82 Rev. 3, Guide to OT Security, Sep 2023. https://csrc.nist.gov/pubs/sp/800/82/r3/final | landing page only | scope; body text NOT read (change management, remote access not verified) |
| attack-ics | MITRE ATT&CK for ICS matrix v20. https://attack.mitre.org/matrices/ics/ | matrix page | 12 tactics; technique names |
| iec62443 | ISA/IEC 62443 series page. https://www.isa.org/standards-and-publications/isa-standards/isa-iec-62443-series-of-standards | series page | parts and scope; standard text NOT read |
| cybics | CybICS, github.com/mniedermaier/CybICS (MIT) | README | testbed; no associated paper found; no change-management description |
| hygrid | Polat & Yolcu, HyGrid-ICS, Zenodo doi:10.5281/zenodo.23250890 v1.1.1 | project provenance | dataset used |
| mitchell14 | Mitchell, Chen. A Survey of Intrusion Detection Techniques for Cyber Physical Systems. ACM Computing Surveys 46(4), 2014, doi:10.1145/2542049 | first page of the preprint PDF (abstract); year/volume from Crossref | classifies CPS IDS by detection technique and audit material |
| umer22 | Umer, Junejo, Jilani, Mathur. ML for Intrusion Detection in ICS: Applications, Challenges, and Recommendations. Int. J. Critical Infrastructure Protection, art. 100516, 2022; arXiv:2202.11917 | abstract page | survey of ML detection methods for ICS |
| lamberts23 | Lamberts, Wolsing, Wagner, Pennekamp, Bauer, Wehrle, Henze. SoK: Evaluations in Industrial Intrusion Detection Research. J. Systems Research 3(1), 2023; arXiv:2311.02929 | abstract page | 609 publications reviewed; weak dataset use, ambiguous metrics |
| mccarthy18 | McCarthy et al. NISTIR 8219, Securing Manufacturing ICS: Behavioral Anomaly Detection, Nov 2018 | PDF text searched, title page read | lists detection of unauthorised configuration changes among capabilities |
| woo26 | Woo, Kim, Heo, Shin. System-aware contextual digital twin for ICS anomaly diagnosis. arXiv:2604.24051 (2026) | abstract page | context = operating state, not approval records |
| huang24 | Huang et al. Large Language Models Cannot Self-Correct Reasoning Yet. ICLR 2024; arXiv:2310.01798 | abstract page | self-correction without external feedback is weak |
| gou24 | Gou et al. CRITIC: LLMs Can Self-Correct with Tool-Interactive Critiquing. ICLR 2024; arXiv:2305.11738 | abstract page | tool-based verification helps |
| du23 | Du, Li, Torralba, Tenenbaum, Mordatch. Improving Factuality and Reasoning in Language Models through Multiagent Debate. arXiv:2305.14325 (2023) | abstract page | debate among model instances |
| yao23 | Yao et al. ReAct: Synergizing Reasoning and Acting in Language Models. ICLR 2023; arXiv:2210.03629 | abstract page (venue from arXiv comment) | reasoning interleaved with tool actions |
| zheng23 | Zheng et al. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. NeurIPS 2023 Datasets and Benchmarks; arXiv:2306.05685 | abstract page | LLM judges approximate human preferences on chat tasks |
| julisch03 | Julisch. Clustering intrusion detection alarms to support root cause analysis. ACM TISSEC 6(4):443-471, 2003 | bibliographic record only (Crossref); abstract NOT read | title-level claim only |
| langner11 | Langner. Stuxnet: Dissecting a Cyberwarfare Weapon. IEEE Security & Privacy 9(3):49-51, 2011 | bibliographic record only (Crossref) | cited as the example of an attack on industrial controllers |
| goh16 | Goh, Adepu, Junejo, Mathur. A Dataset to Support Research in the Design of Secure Water Treatment Systems. CRITIS 2016, LNCS 2017, pp. 88-99 | bibliographic record only (Crossref); publisher page needed a login | SWaT dataset exists; title-level claim only |
| alves18 | Alves, Morris. OpenPLC: An IEC 61131-3 compliant open source industrial controller for cyber security research. Computers & Security 78:364-379, 2018 | bibliographic record only (Crossref) | OpenPLC for the real-controller option |
| claessen00 | Claessen, Hughes. QuickCheck. ICFP 2000, pp. 268-279 | bibliographic record only (Crossref; full title "QuickCheck: A lightweight tool for random testing of Haskell programs" is from our knowledge, not the record) | property-based testing idea |
| mcnemar47 | McNemar. Note on the sampling error of the difference between correlated proportions or percentages. Psychometrika 12:153-157, 1947 | bibliographic record only (Crossref) | paired test |
| wilson27 | Wilson. Probable inference, the law of succession, and statistical inference. JASA 22(158):209-212, 1927 | bibliographic record only (Crossref) | confidence interval |
| rfc2104 | Krawczyk, Bellare, Canetti. HMAC: Keyed-Hashing for Message Authentication. RFC 2104, Feb 1997 | RFC Editor page (abstract, authors, date) | signed webhook |
| fips204 | NIST. FIPS 204, Module-Lattice-Based Digital Signature Standard, Aug 2024, doi:10.6028/NIST.FIPS.204 | title page of the PDF | ML-DSA audit signatures |

**Could not read (not cited):** Morin & Moore, University of Tulsa (ICS IDS alert cost), and the CMU ESORICS 2022 ICS anomaly-detection metrics paper: both PDFs returned no extractable text.

**Open (not done):** a systematic search for change-ticket-aware detection; commercial/open-source OT detector comparison; reading the full NIST and IEC text to verify the control-area mapping in docs/STANDARDS.md.

**Tried and not cited (could not verify):** Mathur & Tippenhauer, SWaT (CySWater 2016); Ahmed, Palleti, Mathur, WADI (CySWATER 2017: metadata only, abstract not read, left out); Morris & Gao, ICS traffic data sets (2014: metadata found, not used); Lemay & Fernandez SCADA data sets (CSET 2016); Taormina et al., BATADAL; Case/E-ISAC report on the 2015 Ukraine attack; Alves-type claims about OpenPLC beyond the title; Holm (1979) and Crosby & Wallach (tamper-evident logging): pages not opened. The text of the paper says no more about the older articles than their titles state.
