/**
 * Publishes the morning briefing to panahovf.github.io/briefing/
 *
 * Paste this into the Apps Script project that already sends the briefing, and run
 * publishBriefingToSite() after the edition has gone out. It finds the briefing that was sent
 * most recently, and commits its HTML to tools/inbox/ in the briefing repository. That push
 * starts the repository's workflow, which turns the email into a page and publishes it.
 *
 * Nothing here converts or formats anything: it hands over the email exactly as it was sent.
 *
 * Before the first run
 *   1. Make a fine-grained token at github.com/settings/personal-access-tokens/new
 *      - Repository access: Only select repositories -> panahovf/briefing
 *      - Permissions: Repository permissions -> Contents -> Read and write
 *   2. In this project: Project Settings -> Script properties -> add
 *      GITHUB_TOKEN = the token
 *   3. Run publishBriefingToSite() once by hand and check the Executions log, then either call
 *      it at the end of the function that sends the drafts, or give it its own trigger a few
 *      minutes after that one.
 *
 * Running it twice on the same morning is harmless: it notices the edition is already there
 * and does nothing.
 */

const BRIEFING_REPO = 'panahovf/briefing';

function publishBriefingToSite() {
  const token = PropertiesService.getScriptProperties().getProperty('GITHUB_TOKEN');
  if (!token) {
    throw new Error('No GITHUB_TOKEN script property. See the note at the top of this file.');
  }

  // 1. The briefing that went out most recently.
  const threads = GmailApp.search('in:sent subject:"Briefing - Morning" newer_than:3d', 0, 10);
  let newest = null;
  for (const thread of threads) {
    for (const message of thread.getMessages()) {
      if (message.getSubject().indexOf('Briefing - Morning') !== 0) continue;
      if (newest === null || message.getDate() > newest.getDate()) newest = message;
    }
  }
  if (newest === null) {
    Logger.log('No briefing sent in the last three days. Nothing to publish.');
    return;
  }

  // 2. The date and the headline both come out of the subject line, which reads
  //    "Briefing - Morning - December 4, 2026: Senate grills Huang · ..."
  const subject = newest.getSubject();
  const parts = subject.match(/^Briefing - Morning - ([A-Za-z]+) (\d+), (\d{4}):\s*(.*)$/);
  if (!parts) {
    throw new Error('Could not read the date out of the subject: ' + subject);
  }
  const months = { January: '01', February: '02', March: '03', April: '04', May: '05', June: '06',
                   July: '07', August: '08', September: '09', October: '10', November: '11', December: '12' };
  const month = months[parts[1]];
  const day = ('0' + parts[2]).slice(-2);
  const date = parts[3] + '-' + month + '-' + day;
  const headline = parts[4];

  // 3. The email's HTML, with the headline written in on the first line so the page can use it.
  const content = '<!-- subject: ' + headline + ' -->\n' + newest.getBody();

  // 4. Commit it. GitHub needs the current sha to replace a file, so look first.
  const path = 'tools/inbox/' + date + '.html';
  const url = 'https://api.github.com/repos/' + BRIEFING_REPO + '/contents/' + path;
  const headers = { Authorization: 'Bearer ' + token, Accept: 'application/vnd.github+json' };

  const look = UrlFetchApp.fetch(url, { headers: headers, muteHttpExceptions: true });
  let sha = null;
  if (look.getResponseCode() === 200) {
    const already = JSON.parse(look.getContentText());
    sha = already.sha;
    const there = Utilities.newBlob(Utilities.base64Decode(already.content.replace(/\n/g, ''))).getDataAsString();
    if (there === content) {
      Logger.log(date + ' is already published. Nothing to do.');
      return;
    }
  }

  const payload = {
    message: 'Edition: ' + parts[1] + ' ' + parts[2] + ', ' + parts[3],
    content: Utilities.base64Encode(content, Utilities.Charset.UTF_8),
  };
  if (sha) payload.sha = sha;

  const put = UrlFetchApp.fetch(url, {
    method: 'put',
    headers: headers,
    contentType: 'application/json',
    payload: JSON.stringify(payload),
    muteHttpExceptions: true,
  });

  if (put.getResponseCode() >= 300) {
    throw new Error('GitHub refused the commit (' + put.getResponseCode() + '): ' + put.getContentText());
  }
  Logger.log('Published ' + date + '. The page follows in a minute or two.');
}
