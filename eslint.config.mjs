import sharedConfig from "@nationalarchives/eslint-config";

export default [...sharedConfig, { ignores: ["**/test-results/**"] }];
