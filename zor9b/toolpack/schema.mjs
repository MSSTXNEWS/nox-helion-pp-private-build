// Один источник правды: системная подсказка для обучения строится из тех же инструментов, что и в рантайме.
import { writeFileSync } from 'node:fs';
import { localTools, webTools, pythonTools, createKnowledge, systemPrompt } from './src/index.js';
const tools = { ...localTools({ knowledge: createKnowledge() }), ...webTools(), ...pythonTools() };
writeFileSync(new URL('../conveyor/system_prompt.txt', import.meta.url), systemPrompt(tools));
console.log(Object.keys(tools).join(' '));
