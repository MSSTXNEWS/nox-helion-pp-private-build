import "./worker-scope";
import { finishSteps } from "../ingress/steps";
import { NewerSceneVersionError } from "../ingress/upgrade-error";
import { prepareSceneSnapshotChunked } from "../store/use-scene";
import { nextLoadBatch, sceneLoadSteps } from "./load-stages";
let input = {};
let stages;
function next() {
  const stage = stages && finishSteps(nextLoadBatch(stages));
  if (!stage) {
    self.postMessage({ kind: "done" });
    return;
  }
  const { nodes, ...header } = stage.snapshot;
  self.postMessage({ kind: "begin", header, rank: stage.rank, bounds: stage.bounds });
  let chunk = [];
  for (const node of Object.values(nodes)) {
    chunk.push(node);
    if (chunk.length === 64) {
      self.postMessage({ kind: "nodes", nodes: chunk });
      chunk = [];
    }
  }
  if (chunk.length) self.postMessage({ kind: "nodes", nodes: chunk });
  self.postMessage({ kind: "publish", final: stage.final });
  if (stage.final) stages = void 0;
}
self.onmessage = async (event) => {
  try {
    const message = event.data;
    if (message.kind === "hello") self.postMessage({ kind: "hello" });
    else if (message.kind === "begin") input = { ...message.header, nodes: /* @__PURE__ */ Object.create(null) };
    else if (message.kind === "records")
      for (const [id, node] of message.nodes) input.nodes[id] = node;
    else if (message.kind === "nodes")
      for (const node of message.nodes) input.nodes[node.id] = node;
    else if (message.kind === "next") next();
    else if (message.kind === "prepare") {
      if (message.json !== void 0) input = JSON.parse(message.json);
      if (!input.nodes || !Array.isArray(input.rootNodeIds)) throw new Error("Invalid scene graph");
      input.hasExplicitPluginInstallState = input.installedPlugins !== void 0;
      input.installedPlugins ??= message.defaultInstalledPlugins ?? [];
      const { port1, port2 } = new MessageChannel();
      try {
        const prepared = await prepareSceneSnapshotChunked(
          input.rootNodeIds.length ? input.nodes : {},
          input.rootNodeIds,
          input,
          {
            storedGraph: message.storedGraph,
            yieldTask: () => new Promise((resolve) => {
              port1.onmessage = () => resolve();
              port2.postMessage(null);
            })
          }
        );
        stages = sceneLoadSteps(prepared, message.activeLevel);
      } finally {
        port1.close();
        port2.close();
      }
      input = {};
      next();
    }
  } catch (error) {
    self.postMessage({
      kind: "error",
      code: error instanceof NewerSceneVersionError ? error.code : void 0,
      error: error instanceof Error ? error.message : String(error)
    });
  }
};
