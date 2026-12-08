from pathlib import Path

p = Path(__file__).with_name('generate_final_project_report.py')
s = p.read_text(encoding='utf-8')
s = s.replace(
    'team-level attribution and attendance are not recorded.',
    'Laukik Rathod is identified as the individual contributor based on the author’s declaration. Attendance remains an official record to confirm.'
)
s = s.replace(
    '- [ ] Full team member names, roles, and each member’s contribution/review.',
    '- [ ] Confirm whether the institution registered this as an individual or team project; if it was officially a team project, add the roster and distinguish Laukik Rathod’s own contribution.'
)
s = s.replace(
    'The report follows the mentor’s 27-section template. It distinguishes implemented, partial and absent work, identifies evidence gaps, and marks all student/team information that must be completed before submission.',
    'The report follows the mentor’s 27-section template. Laukik Rathod is named as the individual author and implementer, based on the author’s declaration. The report distinguishes implemented, partial and absent work, identifies evidence gaps, and marks official details still requiring confirmation.'
)
s = s.replace(
    'This map ties the report’s factual claims and metrics to repository evidence. Commands below were executed on 27 November 2026 unless noted. Secret-bearing `.env` and `.env.docker` were not opened.',
    'This map ties the report’s factual claims and metrics to repository evidence. Attribution of implementation and report authorship to Laukik Rathod reflects the author’s declaration; Git history does not provide complete per-person contribution attribution. Commands below were executed on 27 November 2026 unless noted. Secret-bearing `.env` and `.env.docker` were not opened.'
)
s = s.replace(
    'Operational constraints include model/runtime resource needs, local storage security responsibilities, production configuration requirements, and lack of a public backend. Actual team attendance and contributions are not recorded in repository evidence.',
    'Operational constraints include model/runtime resource needs, local storage security responsibilities, production configuration requirements, and lack of a public backend. Laukik Rathod identifies the documented implementation as individual work; attendance and any official team roster must be confirmed from internship records.'
)
s = s.replace(
    'record team contributions, attendance and mentor review.',
    'confirm official individual/team status, attendance and mentor review.'
)
s = s.replace(
    '- [ ] Team attendance record and contribution confirmation; attendance cannot be inferred from source code.',
    '- [ ] Official attendance record; attendance cannot be inferred from source code.'
)
s = s.replace(
    'attach approved dashboard/login/upload/analysis/report screenshots, add a de-identified sample export, verify the Pages URL and Docker deployment, and record team contributions, attendance and mentor review if the internship requires it.',
    'attach approved dashboard/login/upload/analysis/report screenshots, add a de-identified sample export, verify the Pages URL and Docker deployment, and confirm attendance and mentor review if the internship requires it.'
)
p.write_text(s, encoding='utf-8')
