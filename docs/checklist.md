# Judging review and submission checklist

| Area | Demonstrable evidence | Remaining gap |
|---|---|---|
| Idea and impact | Household constraint, cold exposure measure, community allocation | No field study or beneficiary feedback |
| Built on AWS | Shared Python handler, deployment script, authenticated SDK client, contract tests | Expired session. Obtain a genuine invocation and record the result |
| Design and usability | Original house illustration, responsive dashboard, price shortcuts, reports | Wider accessibility and device testing |
| Execution | 24 automated tests, Edge downloads, live weather and offline demo | Calibration, regional price verification and deployment test |
| Demo video | Timed script with exact inputs and alternatives | Record, upload and check access |

- [ ] Confirm registration, submission fields, allowed AI use and deadline in the [event portal](https://wemakedevs.org/aws/winter). The supplied brief states 20 December 2026 at midnight IST. Resolve the midnight ambiguity with the organizer and submit early.
- [ ] Renew AWS login and follow [deployment](aws_deployment.md). Capture an actual successful result privately. Update AWS status in README and submission text only when verified.
- [ ] Run the tests and load the demo. Compare ₹1,500 and ₹4,200. Check offline labels, reports and the community case.
- [ ] Review authorship, MIT license, dependencies and all files. Repeat credential scanning after edits. Commit any verified status updates before publication.
- [ ] Create an empty public GitHub repository with no initial README. Use the commands below only when ready to publish. Authenticate through the browser or Git Credential Manager. Do not embed credentials in URLs.
- [ ] Verify the repository and video links in a signed-out browser. Replace both placeholders in the submission form. Keep the recording under three minutes and omit private account information.
- [ ] Submit through the official portal, save the confirmation and clean up AWS after judging when permitted.

```powershell
git status --short
git remote add origin https://github.com/YOUR_USERNAME/Cryonexis-Thermal-Twin-AI.git
git push -u origin main
```

The repository was initialized locally with a placeholder non-deliverable author email because Git had no configured email. Configure a verified GitHub noreply address for future commits if desired.
