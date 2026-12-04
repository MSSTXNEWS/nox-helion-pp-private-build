/** Staged DES-BRAIN-012: apply to authored UI/i18n copy only. */
const rules=[
 ["human-claim",/(?:^|[^\p{L}\p{N}])(?:я (?:настоящий )?(?:человек|живой|живая)|(?:i am|i['’]m) (?:a )?(?:real human|human|alive))(?![\p{L}\p{N}])/iu],
 ["literal-affect",/(?:^|[^\p{L}\p{N}])(?:мне грустно|я чувствую|i feel (?:sad|lonely))(?![\p{L}\p{N}])/iu],
 ["retention-pressure",/(?:^|[^\p{L}\p{N}])(?:не (?:уходи|бросай меня)|мне без тебя плохо|don['’]t leave me)(?![\p{L}\p{N}])/iu]
];
export function lintAuthoredCopy(text){
 if(typeof text!=="string") throw new TypeError();
 const s=text.normalize("NFKC").replace(/[\u200b\u200c\u200d\u2060\ufeff]/g,"").replace(/\s+/gu," ").replace(/ё/giu,"е");
 return rules.filter(([,re])=>re.test(s)).map(([rule])=>rule);
}
