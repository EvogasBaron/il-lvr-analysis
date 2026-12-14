// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/access/AccessControl.sol";

/**
 * @title ILCreditToken
 * @notice Token tien ich ERC-20 dung de cap quyen, thanh toan phi mo khoa bao cao du bao IL/LVR
 *         va xac thuc nguoi dung trong he thong Uniswap v3 IL Risk Registry.
 */
contract ILCreditToken is ERC20, AccessControl {
    bytes32 public constant MINTER_ROLE = keccak256("MINTER_ROLE");
    bytes32 public constant BURNER_ROLE = keccak256("BURNER_ROLE");

    event TokensMinted(address indexed to, uint256 amount, address indexed minter);
    event TokensConsumedForAccess(address indexed account, uint256 amount, address indexed caller);

    constructor(address admin) ERC20("IL Credit Token", "ILC") {
        require(admin != address(0), "Invalid admin address");
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(MINTER_ROLE, admin);
        _grantRole(BURNER_ROLE, admin);
        // Cap phat nguon cung khoi tao 100,000 ILC cho admin de phan phoi va demo
        _mint(admin, 100_000 * 10 ** decimals());
    }

    /**
     * @notice Cap (mint) token ILC cho dia chi nguoi dung (chi MINTER_ROLE).
     */
    function mint(address to, uint256 amount) external onlyRole(MINTER_ROLE) {
        require(to != address(0), "Cannot mint to zero address");
        require(amount > 0, "Amount must be greater than zero");
        _mint(to, amount);
        emit TokensMinted(to, amount, msg.sender);
    }

    /**
     * @notice Tieu thu (burn) token ILC khi nguoi dung mo khoa bao cao rui ro tren Registry.
     *         Yeu cau nguoi dung da approve cho contract goi ham (vi du ILRiskRegistry).
     */
    function burnFromAccess(address account, uint256 amount) external onlyRole(BURNER_ROLE) {
        require(account != address(0), "Invalid account");
        require(amount > 0, "Amount must be greater than zero");
        _spendAllowance(account, _msgSender(), amount);
        _burn(account, amount);
        emit TokensConsumedForAccess(account, amount, msg.sender);
    }
}
