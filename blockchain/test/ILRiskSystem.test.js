const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("ILCreditToken & ILRiskRegistry System", function () {
  let token, registry;
  let admin, analyst, viewer, guest;
  const ACCESS_FEE = ethers.parseEther("10");

  beforeEach(async function () {
    [admin, analyst, viewer, guest] = await ethers.getSigners();

    const Token = await ethers.getContractFactory("ILCreditToken");
    token = await Token.deploy(admin.address);
    await token.waitForDeployment();

    const Registry = await ethers.getContractFactory("ILRiskRegistry");
    registry = await Registry.deploy(admin.address, await token.getAddress(), ACCESS_FEE);
    await registry.waitForDeployment();

    const BURNER_ROLE = await token.BURNER_ROLE();
    await token.grantRole(BURNER_ROLE, await registry.getAddress());

    await registry.assignAnalyst(analyst.address);
    await registry.assignViewer(viewer.address);
    await token.mint(viewer.address, ethers.parseEther("100"));
  });

  it("Nghiep vu 1 & 2: Analyst dang ky bao cao voi 3 IPFS CID va xac minh nguong rui ro", async function () {
    await registry
      .connect(analyst)
      .registerRiskReport(
        "WETH/USDC 0.05%",
        -1000,
        1000,
        7,
        320,
        "QmPdfReportCid123",
        "QmPngFigureCid456",
        "QmJsonMetadataCid789",
        true
      );

    expect(await registry.getReportCount()).to.equal(1);

    // Xac minh nguong: 320 bps <= 400 bps (nhung > 70% * 400 = 280) => WARNING (2)
    await registry.connect(analyst).verifyRiskThreshold(1, 400);
    let rep = await registry.getReport(1);
    expect(rep.status).to.equal(2);

    // Xac minh nguong chat hon: 320 bps > 250 bps => CRITICAL (3)
    await registry.connect(admin).verifyRiskThreshold(1, 250);
    rep = await registry.getReport(1);
    expect(rep.status).to.equal(3);
  });

  it("Rang buoc logic: Chan tick khong hop le, horizon sai, thieu CID, va vi pham RBAC", async function () {
    // Guest khong co quyen ANALYST
    await expect(
      registry
        .connect(guest)
        .registerRiskReport("WETH/USDC", -100, 100, 1, 120, "p", "i", "m", false)
    ).to.be.revertedWith("RBAC: caller must be ANALYST or ADMIN");

    // tickLower >= tickUpper
    await expect(
      registry
        .connect(analyst)
        .registerRiskReport("WETH/USDC", 500, 500, 1, 120, "p", "i", "m", false)
    ).to.be.revertedWith("Invalid tick range: tickLower >= tickUpper");

    // horizon != 1, 7, 30
    await expect(
      registry
        .connect(analyst)
        .registerRiskReport("WETH/USDC", -500, 500, 14, 120, "p", "i", "m", false)
    ).to.be.revertedWith("Invalid horizon: must be 1, 7, or 30 days");

    // Thieu 1 trong 3 IPFS CID
    await expect(
      registry
        .connect(analyst)
        .registerRiskReport("WETH/USDC", -500, 500, 7, 120, "p", "", "m", false)
    ).to.be.revertedWith("All 3 IPFS CIDs (PDF, PNG, JSON) are required");

    // Khoa bao cao xong thi khong duoc verify lai
    await registry
      .connect(analyst)
      .registerRiskReport("WETH/USDC", -500, 500, 7, 120, "p", "i", "m", false);
    await registry.connect(admin).lockReport(1);
    await expect(registry.connect(analyst).verifyRiskThreshold(1, 200)).to.be.revertedWith(
      "Report is locked and immutable"
    );
  });

  it("Nghiep vu Token ERC-20 & RBAC: mint, transfer, approve va unlockReportWithToken", async function () {
    await registry
      .connect(analyst)
      .registerRiskReport("wstETH/ETH 0.01%", -50, 50, 30, 45, "pdf1", "png1", "json1", true);

    // Truoc khi mo khoa, Viewer chua duoc truy xuat bao cao ma hoa
    expect(await registry.canAccessEncryptedCids(1, viewer.address)).to.equal(false);
    expect(await registry.canAccessEncryptedCids(1, guest.address)).to.equal(false);

    // Chuyen token tu viewer sang analyst (transfer)
    await token.connect(viewer).transfer(analyst.address, ethers.parseEther("20"));
    expect(await token.balanceOf(viewer.address)).to.equal(ethers.parseEther("80"));

    // Viewer approve va thanh toan 10 ILC de mo khoa bao cao
    await token.connect(viewer).approve(await registry.getAddress(), ACCESS_FEE);
    await registry.connect(viewer).unlockReportWithToken(1);

    expect(await token.balanceOf(viewer.address)).to.equal(ethers.parseEther("70"));
    expect(await registry.canAccessEncryptedCids(1, viewer.address)).to.equal(true);
    expect(await registry.getUserRole(viewer.address)).to.equal("VIEWER");
    expect(await registry.getUserRole(guest.address)).to.equal("GUEST");
  });
});
