const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
  const signers = await hre.ethers.getSigners();
  const deployer = signers[0];
  const analyst = signers[1] || deployer;
  const viewer = signers[2] || deployer;

  console.log("Deploying contracts with account:", deployer.address);
  console.log("Network:", hre.network.name);

  // 1. Deploy ILCreditToken (ERC-20)
  const TokenFactory = await hre.ethers.getContractFactory("ILCreditToken");
  const token = await TokenFactory.deploy(deployer.address);
  await token.waitForDeployment();
  const tokenAddress = await token.getAddress();
  console.log("ILCreditToken deployed at:", tokenAddress);

  // 2. Deploy ILRiskRegistry (access fee = 10 ILC)
  const initialAccessFee = hre.ethers.parseEther("10");
  const RegistryFactory = await hre.ethers.getContractFactory("ILRiskRegistry");
  const registry = await RegistryFactory.deploy(
    deployer.address,
    tokenAddress,
    initialAccessFee
  );
  await registry.waitForDeployment();
  const registryAddress = await registry.getAddress();
  console.log("ILRiskRegistry deployed at:", registryAddress);

  // 3. Cap BURNER_ROLE cho ILRiskRegistry de co the burn ILC khi mo khoa bao cao
  const BURNER_ROLE = await token.BURNER_ROLE();
  const txBurner = await token.grantRole(BURNER_ROLE, registryAddress);
  await txBurner.wait();

  // 4. Cap quyen mau va mint token demo neu dang chay local hardhat/localhost
  if (signers.length >= 3) {
    await (await registry.assignAnalyst(analyst.address)).wait();
    await (await registry.assignViewer(viewer.address)).wait();
    await (await token.mint(analyst.address, hre.ethers.parseEther("500"))).wait();
    await (await token.mint(viewer.address, hre.ethers.parseEther("200"))).wait();
    console.log("Granted ANALYST to:", analyst.address);
    console.log("Granted VIEWER to:", viewer.address);
  }

  // 5. Luu ABI va dia chi contract de Python Web3.py / Streamlit doc truc tiep
  const tokenArtifact = await hre.artifacts.readArtifact("ILCreditToken");
  const registryArtifact = await hre.artifacts.readArtifact("ILRiskRegistry");

  const deploymentInfo = {
    network: hre.network.name,
    chainId: Number((await hre.ethers.provider.getNetwork()).chainId),
    deployer: deployer.address,
    contracts: {
      ILCreditToken: {
        address: tokenAddress,
        abi: tokenArtifact.abi,
      },
      ILRiskRegistry: {
        address: registryAddress,
        abi: registryArtifact.abi,
      },
    },
    sampleAccounts: {
      admin: deployer.address,
      analyst: analyst.address,
      viewer: viewer.address,
    },
    deployedAt: new Date().toISOString(),
  };

  const outDir = path.resolve(__dirname, "..", "deployments");
  fs.mkdirSync(outDir, { recursive: true });
  const outPath = path.join(outDir, "latest.json");
  fs.writeFileSync(outPath, JSON.stringify(deploymentInfo, null, 2), "utf8");
  console.log("Saved deployment info to:", outPath);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
