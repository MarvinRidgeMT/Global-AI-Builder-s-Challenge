// Run: node --test frontend/lib/askHelp.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { helpLink, helperFromSearch, mailtoHref, smsHref } from "./askHelp.ts";

const read = (name) => JSON.parse(readFileSync(new URL(`../messages/${name}.json`, import.meta.url), "utf8"));

test("the help link is the home page with helper mode on, whatever page it was made on", () => {
  assert.equal(helpLink("https://billback-ten.vercel.app"), "https://billback-ten.vercel.app/?helper=1");
  assert.equal(helpLink("http://localhost:3456"), "http://localhost:3456/?helper=1");
});

test("?helper=1 turns helper mode on; anything else doesn't", () => {
  assert.equal(helperFromSearch("?helper=1"), true);
  assert.equal(helperFromSearch("?x=2&helper=1"), true);
  assert.equal(helperFromSearch(""), false);
  assert.equal(helperFromSearch("?helper=0"), false);
  assert.equal(helperFromSearch("?helper=true"), false);
});

test("text and email links carry the message, encoded", () => {
  const body = "Can you help me? https://billback-ten.vercel.app/?helper=1";
  assert.equal(smsHref(body), "sms:?&body=" + encodeURIComponent(body));
  assert.ok(!smsHref(body).includes(" "));
  const mail = mailtoHref("Help & thanks", body);
  assert.ok(mail.startsWith("mailto:?subject=Help%20%26%20thanks&body="));
  assert.ok(decodeURIComponent(mail).endsWith(body));
});

test("the message exists in English and Spanish, includes the link, and asks for nothing private", () => {
  for (const [name, catalog] of [["en", read("en")], ["es", read("es")]]) {
    const msg = catalog["askhelp.message"];
    assert.ok(msg.includes("{link}"), `${name} message has no {link}`);
    assert.ok(!/\$|\d{3}/.test(msg.replace("{link}", "")), `${name} message should carry no amounts or numbers`);
    assert.ok(catalog["askhelp.button"] && catalog["askhelp.email_subject"], `${name} strings missing`);
  }
});
