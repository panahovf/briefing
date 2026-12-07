/**
 * Auto-Send Drafts, and publish the morning briefing to the site
 *
 * Sends any draft whose subject starts with "Briefing" during two windows:
 *   - 7:00-7:59 AM
 *   - 5:00-5:59 PM
 * (the script's own timezone, set in Project Settings)
 *
 * A morning briefing is also published to panahovf.github.io/briefing/: the email's HTML is
 * committed to tools/inbox/ in the briefing repository, and that push starts the workflow that
 * turns it into a page. Nothing is reformatted here; the email goes over exactly as sent.
 *
 * SETUP
 * 1. script.google.com -> this project -> paste this file over the old one.
 * 2. Trigger (clock icon): sendMarkedDrafts, time-driven, minutes timer, every 1 minute.
 *    The trigger fires every minute but only acts during the two windows.
 * 3. For publishing, make a fine-grained token at github.com/settings/personal-access-tokens/new
 *      Repository access: Only select repositories -> panahovf/briefing
 *      Permissions: + Add permissions -> Contents -> Read and write
 *    Then Project Settings -> Script properties -> add GITHUB_TOKEN = that token.
 *
 * SAFETY
 * - Only drafts whose subject starts with "Briefing" are sent.
 * - Only runs during the two windows.
 * - Publishing can never stop an email going out: it runs after the send, in its own try/catch.
 * - Only subjects that read "Briefing - Morning - <Month> <D>, <YYYY>: ..." are published, so an
 *   evening or one-off briefing is sent and left alone.
 * - Publishing the same morning twice does nothing the second time.
 * - Every action is logged (View -> Executions).
 */

const SUBJECT_PREFIX = "Briefing";
const BRIEFING_REPO = "panahovf/briefing";

function sendMarkedDrafts() {
  if (!isWithinSendWindow()) return;

  const drafts = GmailApp.getDrafts();
  let sentCount = 0;

  for (const draft of drafts) {
    const message = draft.getMessage();
    const subject = message.getSubject();

    if (subject && subject.startsWith(SUBJECT_PREFIX)) {
      try {
        // take the body before sending: a sent message takes a moment to become searchable
        const body = message.getBody();
        draft.send();
        sentCount++;
        Logger.log("Sent: " + subject);

        // the site comes second, and never gets in the way of the email
        try {
          publishBriefingToSite(subject, body);
        } catch (publishError) {
          Logger.log("Sent but not published '" + subject + "': " + publishError.message);
        }
      } catch (e) {
        Logger.log("Failed to send '" + subject + "': " + e.message);
      }
    }
  }

  if (sentCount > 0) {
    Logger.log("Total drafts sent: " + sentCount);
  }
}

function isWithinSendWindow() {
  const now = new Date();
  const hour = now.getHours(); // Uses the script's timezone (set in Project Settings)

  // Window 1: 7:00-7:59 AM
  // Window 2: 5:00-5:59 PM (17:00-17:59)
  return (hour === 7 || hour === 17);
}

/**
 * Commits a morning briefing to the site's repository.
 *
 * Called by sendMarkedDrafts with the subject and body it has just sent. Run it with no
 * arguments to publish the most recent morning briefing again (useful for a first test, or to
 * repost one by hand).
 */
function publishBriefingToSite(subject, html) {
  const token = PropertiesService.getScriptProperties().getProperty("GITHUB_TOKEN");
  if (!token) {
    throw new Error("No GITHUB_TOKEN script property. See SETUP at the top of this file.");
  }

  // Run by hand: find the morning briefing sent most recently.
  if (!subject || !html) {
    const threads = GmailApp.search('in:sent subject:"Briefing - Morning" newer_than:3d', 0, 10);
    let newest = null;
    for (const thread of threads) {
      for (const message of thread.getMessages()) {
        if (message.getSubject().indexOf("Briefing - Morning") !== 0) continue;
        if (newest === null || message.getDate() > newest.getDate()) newest = message;
      }
    }
    if (newest === null) {
      Logger.log("No morning briefing sent in the last three days. Nothing to publish.");
      return;
    }
    subject = newest.getSubject();
    html = newest.getBody();
  }

  // The date and the headline both come out of the subject line, which reads
  // "Briefing - Morning - December 4, 2026: Senate grills Huang ...".
  const parts = subject.match(/^Briefing - Morning - ([A-Za-z]+) (\d+), (\d{4}):\s*(.*)$/);
  if (!parts) {
    Logger.log("Not a morning briefing, so not published: " + subject);
    return;
  }
  const months = { January: "01", February: "02", March: "03", April: "04", May: "05", June: "06",
                   July: "07", August: "08", September: "09", October: "10", November: "11", December: "12" };
  const date = parts[3] + "-" + months[parts[1]] + "-" + ("0" + parts[2]).slice(-2);

  // The headline goes in on the first line, so the page can use it as its title.
  const content = "<!-- subject: " + parts[4] + " -->\n" + html;

  // GitHub needs the current sha to replace a file, so look before committing.
  const url = "https://api.github.com/repos/" + BRIEFING_REPO + "/contents/tools/inbox/" + date + ".html";
  const headers = { Authorization: "Bearer " + token, Accept: "application/vnd.github+json" };

  const look = UrlFetchApp.fetch(url, { headers: headers, muteHttpExceptions: true });
  let sha = null;
  if (look.getResponseCode() === 200) {
    const already = JSON.parse(look.getContentText());
    sha = already.sha;
    const there = Utilities.newBlob(Utilities.base64Decode(already.content.replace(/\n/g, ""))).getDataAsString();
    if (there === content) {
      Logger.log(date + " is already published. Nothing to do.");
      return;
    }
  }

  const payload = {
    message: "Edition: " + parts[1] + " " + parts[2] + ", " + parts[3],
    content: Utilities.base64Encode(content, Utilities.Charset.UTF_8),
  };
  if (sha) payload.sha = sha;

  const put = UrlFetchApp.fetch(url, {
    method: "put",
    headers: headers,
    contentType: "application/json",
    payload: JSON.stringify(payload),
    muteHttpExceptions: true,
  });

  if (put.getResponseCode() >= 300) {
    throw new Error("GitHub refused the commit (" + put.getResponseCode() + "): " + put.getContentText());
  }
  Logger.log("Published " + date + ". The page follows in a minute or two.");
}
