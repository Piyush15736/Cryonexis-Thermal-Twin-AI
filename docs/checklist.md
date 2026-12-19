# Recording and submission checklist

| Judging area | Evidence | Gap |
|---|---|---|
| Idea and impact | Household spending choices and community funding | No field study |
| Built on AWS | Private Lambda deployed and verified in Mumbai with signed dashboard calls | Browser sessions require local authorized credentials |
| Design | Responsive navigation, interactive heat-flow twin, mobile overview | Wider accessibility and device testing |
| Execution | 33 tests, Edge downloads, live weather, offline fallback and cloud checks | Local quotes and calibration |
| Video | [Timed narration](demo_script.md) | Record and upload |

## Before recording

- [ ] Check registration, submission fields, AI disclosures and the deadline on the [organizer portal](https://wemakedevs.org/aws/winter). Submit early.
- [ ] Open http://127.0.0.1:8501 at 1440 × 900 or larger. Use 90–100% zoom. Keep the sidebar visible and scroll to the top.
- [ ] Use Windows Do Not Disturb. Hide bookmarks, other tabs, account identifiers, terminals and AWS consoles. Capture the browser window only.
- [ ] Check microphone input and listen to a ten-second test clip. Aim for 1080p at 30 fps and a total runtime of 2:45.
- [ ] Keep local mode on. Open the [earlier signed verification](../assets/aws-verified.png) in a separate tab. Clearly identify it as earlier evidence. Skip Test AWS Connection during recording to avoid new charges.
- [ ] Load Demo Scenario. Confirm simulated Delhi, 18 °C reference, ₹1,500 and 83.42 baseline degree-hours in the comparison below the house. Rehearse the local path once.
- [ ] Start recording and follow the script. Hold the pointer away from key figures. Pause briefly on 19 packages, 9.49 avoided and the actual AWS match.
- [ ] Review the exported video from beginning to end. Verify readable numbers, clear sound, no credentials or notifications, and runtime below three minutes.

## Submit

- [ ] Upload the recording, check playback without signing in and replace the video placeholder in [submission text](submission_description.md).
- [ ] Verify public repository access and confirm the entry includes team name, solo developer, AI tools and the prototype limitations.
- [ ] Submit through the organizer portal, save the confirmation and retain the function while judging requires it. See [cleanup](aws_deployment.md) afterward.
