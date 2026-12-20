# Chrome Web Store checklist

1. Use the [publisher dashboard](https://chrome.google.com/webstore/devconsole). Google requires developer registration, a one-time fee for new publishers, and two-step verification. Only the owner should accept agreements or pay.
2. Run the Windows build and inspect Sidequest-browser.zip. Its root must contain manifest.json, all scripts, CSS and four icons. Do not upload the installer or source archive.
3. Create an item with the extension ZIP. Describe its single purpose as asking and reopening questions attached to passages in a long AI conversation. Add an actual 1280 by 800 screenshot using only synthetic text and a 440 by 280 promotional tile. Use English and Productivity. Disclose the separate same-provider chat, account quota and context limits.
4. Complete the privacy questionnaire accurately. Disclose website content, communications and conversation URLs. Explain that storage keeps passage anchors and threads locally. The content scripts need the three provider domains to read selections and model labels, open a same-site question and display the answer. All extension code ships in the ZIP. Provide the hosted privacy policy and support URL.
5. Test the exact archive in a clean Chrome profile and signed-in test accounts. Verify consent, deletion, model mismatch, long chats and tab switching. Review the listing, choose public distribution and submit for review. After approval, verify installation in a fresh profile and replace the preview instructions with the real listing link.

[Registration](https://developer.chrome.com/docs/webstore/register) · [Publishing](https://developer.chrome.com/docs/webstore/publish) · [Store images](https://developer.chrome.com/docs/webstore/images)

## Listing copy

**Sidequest**

Select a passage, ask in a separate chat and return to the exact words.

Reading a long answer and stuck on one sentence? Select it and click Ask here. Move the popup out of the way while you read. Open Saved to revisit a question or click a marker to jump back to the passage.

Sidequest works in saved conversations on ChatGPT, Claude and Gemini with English controls. It saves your side threads in this browser profile. Asking opens a separate chat on the same service and sends the question, selection, side history and loaded conversation text. Long chats use excerpts. Your usual account limits apply.

Sidequest checks visible model labels. Auto modes may choose different models. Files and workspace settings do not carry over. Keep the original conversation available so Sidequest can find the passage again.

## Publisher materials

- Upload only Sidequest-browser.zip. The separate Sidequest-store-kit.zip contains this guide, sidequest.png (screenshot with sample text) and tile.png (small promotional image).
- Privacy policy https://aryaanay.github.io/Sidequest/privacy.html
- Support https://github.com/aryaanay/Sidequest/issues
- Reviewer test: Sign in on a supported site and open a saved conversation. Select part of a response, click Ask here, enter a short question and press Ask. Check the separate tab, then return to the original page. Reload, open Saved, jump to the passage and delete the thread. The separate provider chat remains until deleted there.
- After public approval, share the listing URL. Chrome asks each user to confirm adding the extension. No Windows installer or Developer mode is needed for a store install.
