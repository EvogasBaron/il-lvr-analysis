// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/access/AccessControl.sol";
import "./ILCreditToken.sol";

/**
 * @title ILRiskRegistry
 * @notice Hop dong thong minh luu tru ho so du bao rui ro Impermanent Loss (IL/LVR),
 *         lien ket 3 loai tai nguyen IPFS (PDF, PNG, JSON), kiem soat truy cap RBAC,
 *         va tich hop thanh toan/xac thuc bang ERC-20 ILCreditToken.
 */
contract ILRiskRegistry is AccessControl {
    bytes32 public constant ANALYST_ROLE = keccak256("ANALYST_ROLE");
    bytes32 public constant VIEWER_ROLE = keccak256("VIEWER_ROLE");

    enum RiskStatus {
        PENDING,
        SAFE,
        WARNING,
        CRITICAL
    }

    struct RiskReport {
        uint256 id;
        string poolName;
        int24 tickLower;
        int24 tickUpper;
        uint16 horizonDays;
        uint256 predictedILBps; // Don vi basis points: 100 bps = 1.00%
        string pdfCid;
        string imageCid;
        string metadataCid;
        bool isEncrypted;
        bool locked;
        RiskStatus status;
        address analyst;
        uint256 createdAt;
    }

    ILCreditToken public immutable creditToken;
    uint256 public accessFee;
    uint256 private _nextReportId = 1;

    mapping(uint256 => RiskReport) private _reports;
    mapping(uint256 => mapping(address => bool)) public hasUnlocked;

    event ReportRegistered(
        uint256 indexed reportId,
        string poolName,
        uint16 horizonDays,
        uint256 predictedILBps,
        address indexed analyst
    );
    event RiskVerified(
        uint256 indexed reportId,
        RiskStatus status,
        uint256 maxAllowedILBps,
        address indexed verifier
    );
    event ReportUnlocked(uint256 indexed reportId, address indexed viewer, uint256 feePaid);
    event ReportLocked(uint256 indexed reportId, address indexed admin);
    event RoleAssigned(address indexed account, string roleName);

    constructor(address admin, address tokenAddress, uint256 initialAccessFee) {
        require(admin != address(0), "Invalid admin address");
        require(tokenAddress != address(0), "Invalid token address");
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(ANALYST_ROLE, admin);
        _grantRole(VIEWER_ROLE, admin);
        creditToken = ILCreditToken(tokenAddress);
        accessFee = initialAccessFee;
    }

    // === Nghiep vu 1: Dang ky ho so phan tich rui ro & 3 IPFS CID ===
    function registerRiskReport(
        string calldata poolName,
        int24 tickLower,
        int24 tickUpper,
        uint16 horizonDays,
        uint256 predictedILBps,
        string calldata pdfCid,
        string calldata imageCid,
        string calldata metadataCid,
        bool isEncrypted
    ) external returns (uint256 reportId) {
        // Rang buoc 1: Kiem tra quyen RBAC
        require(
            hasRole(ANALYST_ROLE, msg.sender) || hasRole(DEFAULT_ADMIN_ROLE, msg.sender),
            "RBAC: caller must be ANALYST or ADMIN"
        );
        // Rang buoc 2: Kiem tra tinh hop le cua du lieu dau vao
        require(bytes(poolName).length > 0, "Pool name required");
        require(tickLower < tickUpper, "Invalid tick range: tickLower >= tickUpper");
        require(
            horizonDays == 1 || horizonDays == 7 || horizonDays == 30,
            "Invalid horizon: must be 1, 7, or 30 days"
        );
        require(
            bytes(pdfCid).length > 0 &&
                bytes(imageCid).length > 0 &&
                bytes(metadataCid).length > 0,
            "All 3 IPFS CIDs (PDF, PNG, JSON) are required"
        );

        reportId = _nextReportId++;
        _reports[reportId] = RiskReport({
            id: reportId,
            poolName: poolName,
            tickLower: tickLower,
            tickUpper: tickUpper,
            horizonDays: horizonDays,
            predictedILBps: predictedILBps,
            pdfCid: pdfCid,
            imageCid: imageCid,
            metadataCid: metadataCid,
            isEncrypted: isEncrypted,
            locked: false,
            status: RiskStatus.PENDING,
            analyst: msg.sender,
            createdAt: block.timestamp
        });

        hasUnlocked[reportId][msg.sender] = true;
        emit ReportRegistered(reportId, poolName, horizonDays, predictedILBps, msg.sender);
    }

    // === Nghiep vu 2: Xac minh nguong rui ro IL/LVR va cap nhat trang thai ===
    function verifyRiskThreshold(uint256 reportId, uint256 maxAllowedILBps) external {
        require(
            hasRole(ANALYST_ROLE, msg.sender) || hasRole(DEFAULT_ADMIN_ROLE, msg.sender),
            "RBAC: caller must be ANALYST or ADMIN"
        );
        require(reportId > 0 && reportId < _nextReportId, "Report does not exist");
        RiskReport storage report = _reports[reportId];
        require(!report.locked, "Report is locked and immutable");
        require(maxAllowedILBps > 0, "Threshold must be positive");

        if (report.predictedILBps <= (maxAllowedILBps * 70) / 100) {
            report.status = RiskStatus.SAFE;
        } else if (report.predictedILBps <= maxAllowedILBps) {
            report.status = RiskStatus.WARNING;
        } else {
            report.status = RiskStatus.CRITICAL;
        }

        emit RiskVerified(reportId, report.status, maxAllowedILBps, msg.sender);
    }

    // === Nghiep vu 3: Mo khoa truy xuat bao cao bang ERC-20 Token & Doc du lieu ===
    function unlockReportWithToken(uint256 reportId) external {
        require(reportId > 0 && reportId < _nextReportId, "Report does not exist");
        require(
            hasRole(VIEWER_ROLE, msg.sender) ||
                hasRole(ANALYST_ROLE, msg.sender) ||
                hasRole(DEFAULT_ADMIN_ROLE, msg.sender),
            "RBAC: caller has no access role"
        );
        require(!hasUnlocked[reportId][msg.sender], "Report already unlocked for user");

        if (accessFee > 0) {
            creditToken.burnFromAccess(msg.sender, accessFee);
        }
        hasUnlocked[reportId][msg.sender] = true;
        emit ReportUnlocked(reportId, msg.sender, accessFee);
    }

    function getReport(uint256 reportId) external view returns (RiskReport memory) {
        require(reportId > 0 && reportId < _nextReportId, "Report does not exist");
        return _reports[reportId];
    }

    function getReportCount() external view returns (uint256) {
        return _nextReportId - 1;
    }

    function canAccessEncryptedCids(uint256 reportId, address user) external view returns (bool) {
        if (reportId == 0 || reportId >= _nextReportId) {
            return false;
        }
        if (hasRole(DEFAULT_ADMIN_ROLE, user) || hasRole(ANALYST_ROLE, user)) {
            return true;
        }
        return hasRole(VIEWER_ROLE, user) && hasUnlocked[reportId][user];
    }

    // === Quan tri RBAC & Khoa bao cao ===
    function assignAnalyst(address account) external onlyRole(DEFAULT_ADMIN_ROLE) {
        require(account != address(0), "Invalid address");
        _grantRole(ANALYST_ROLE, account);
        _grantRole(VIEWER_ROLE, account);
        emit RoleAssigned(account, "ANALYST");
    }

    function assignViewer(address account) external onlyRole(DEFAULT_ADMIN_ROLE) {
        require(account != address(0), "Invalid address");
        _grantRole(VIEWER_ROLE, account);
        emit RoleAssigned(account, "VIEWER");
    }

    function revokeUserRole(bytes32 role, address account) external onlyRole(DEFAULT_ADMIN_ROLE) {
        require(account != msg.sender || role != DEFAULT_ADMIN_ROLE, "Cannot revoke own admin role");
        _revokeRole(role, account);
    }

    function lockReport(uint256 reportId) external onlyRole(DEFAULT_ADMIN_ROLE) {
        require(reportId > 0 && reportId < _nextReportId, "Report does not exist");
        _reports[reportId].locked = true;
        emit ReportLocked(reportId, msg.sender);
    }

    function setAccessFee(uint256 newFee) external onlyRole(DEFAULT_ADMIN_ROLE) {
        accessFee = newFee;
    }

    function getUserRole(address account) external view returns (string memory) {
        if (hasRole(DEFAULT_ADMIN_ROLE, account)) return "ADMIN";
        if (hasRole(ANALYST_ROLE, account)) return "ANALYST";
        if (hasRole(VIEWER_ROLE, account)) return "VIEWER";
        return "GUEST";
    }
}
