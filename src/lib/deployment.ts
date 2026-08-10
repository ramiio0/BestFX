import deployment from "../../deployment.json";

export const currentContractSourceHash = "5b2f6cd3908221fc4edcb473d6a405ff67113ac7df528018f005ee13998cd4a8";
export const deploymentMatchesSource = deployment.sourceHash === currentContractSourceHash;
export const contractAddress = (deploymentMatchesSource ? deployment.contractAddress : "") as `0x${string}` | "";
export const contractExplorerUrl = contractAddress ? `${deployment.explorerBaseUrl}/address/${contractAddress}` : deployment.explorerBaseUrl;
