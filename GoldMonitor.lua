-- GoldMonitor.lua v1.0.10
-- 魔兽世界 12.0 金币监控插件
-- 监控所有角色的背包金币和战团银行金币变化
-- GitHub: https://github.com/lishewen/wow-gold-monitor

local function GetCharacterKey()
    local name = UnitName("player")
    local realm = GetRealmName()
    return name .. "-" .. realm
end

local function FormatGold(copper)
    local gold = floor(copper / 10000)
    local silver = floor((copper % 10000) / 100)
    local copperRemainder = copper % 100
    return string.format("%d 金%d 银%d 铜", gold, silver, copperRemainder)
end

local function RecordGoldData(source)
    local charKey = GetCharacterKey()
    local currentTime = time()
    
    local bagGold = GetMoney() or 0
    local bankGold = 0
    
    -- 战团银行数据（使用 C_Bank.FetchDepositedMoney，bankType 2 = 战团银行）
    local warbandGold = 0
    local function TryGetWarbandGold()
        if C_Bank and type(C_Bank.FetchDepositedMoney) == "function" then
            local s, r = pcall(function() return C_Bank.FetchDepositedMoney(2) end)
            if s and r and r > 0 then return r, "C_Bank.FetchDepositedMoney" end
        end
        return 0, "none"
    end
    
    warbandGold = TryGetWarbandGold()
    
    -- 初始化数据库
    if not GoldMonitorDB then
        GoldMonitorDB = {
            __version = "1.0.10",
            characters = {},
            warbandBank = {
                lastUpdate = 0,
                gold = 0,
                sharedBy = {},
                lastRecorded = {}
            }
        }
    end
    if not GoldMonitorDB.characters then
        GoldMonitorDB.characters = {}
    end
    if not GoldMonitorDB.warbandBank then
        GoldMonitorDB.warbandBank = {
            lastUpdate = 0,
            gold = 0,
            sharedBy = {},
            lastRecorded = {}
        }
    end
    
    -- 记录角色数据
    if not GoldMonitorDB.characters[charKey] then
        GoldMonitorDB.characters[charKey] = {
            lastUpdate = currentTime,
            bagGold = bagGold,
            bankGold = bankGold,
            dailyChange = 0,
            totalGold = bagGold,
            history = {}
        }
        print("|cff00ff00[金币监控]|r 首次记录：" .. charKey .. " | " .. FormatGold(bagGold))
    else
        local charData = GoldMonitorDB.characters[charKey]
        local change = bagGold - (charData.bagGold or 0)
        charData.lastUpdate = currentTime
        charData.bagGold = bagGold
        charData.totalGold = bagGold
        charData.dailyChange = change
        if change ~= 0 then
            local color = change > 0 and "|cff00ff00+" or "|cffff0000-"
            print("|cff00ff00[金币监控]|r 变化：" .. color .. FormatGold(math.abs(change)) .. "|r")
        end
    end
    
    -- 记录战团银行
    local wb = GoldMonitorDB.warbandBank
    wb.lastUpdate = currentTime
    wb.gold = warbandGold
    
    if not wb.sharedBy then wb.sharedBy = {} end
    local found = false
    for _, name in ipairs(wb.sharedBy) do
        if name == charKey then found = true; break end
    end
    if not found then table.insert(wb.sharedBy, charKey) end
    
    if not wb.lastRecorded then wb.lastRecorded = {} end
    wb.lastRecorded[charKey] = { timestamp = currentTime, gold = warbandGold }
    
    if warbandGold > 0 then
        print("|cff00ff00[金币监控]|r 战团银行：" .. FormatGold(warbandGold))
    end
end

-- 事件处理
local frame = CreateFrame("Frame")
frame:RegisterEvent("PLAYER_LOGIN")
frame:RegisterEvent("PLAYER_MONEY")
frame:RegisterEvent("PLAYER_LOGOUT")
frame:RegisterEvent("BANKFRAME_OPENED")

frame:SetScript("OnEvent", function(self, event, ...)
    if event == "PLAYER_LOGIN" then
        if not GoldMonitorDB then
            GoldMonitorDB = { __version = "1.0.10", characters = {}, warbandBank = { gold = 0, sharedBy = {}, lastRecorded = {} } }
            print("|cff00ff00[金币监控]|r 数据库初始化")
        else
            print("|cff00ff00[金币监控]|r 数据库已加载")
            local count = 0
            for _ in pairs(GoldMonitorDB.characters or {}) do count = count + 1 end
            print("|cff00ff00[金币监控]|r 角色数：" .. count)
        end
        C_Timer.After(1, function() RecordGoldData("login") end)
    elseif event == "PLAYER_MONEY" then
        RecordGoldData("money")
    elseif event == "BANKFRAME_OPENED" then
        print("|cff00ff00[金币监控]|r 检测到银行界面")
        C_Timer.After(2, function() RecordGoldData("bank") end)
    elseif event == "PLAYER_LOGOUT" then
        print("|cff00ff00[金币监控]|r 数据已保存")
    end
end)

-- 命令
SLASH_GOLDMONITOR1 = "/goldmonitor"
SLASH_GOLDMONITOR2 = "/goldmon"
SLASH_GOLDMONITOR3 = "/gmon"

SlashCmdList["GOLDMONITOR"] = function(msg)
    local cmd = msg:lower():trim()
    
    if cmd == "reset" then
        GoldMonitorDB = nil
        print("|cffff0000[金币监控]|r 已重置，请/reload")
    elseif cmd == "status" then
        local key = GetCharacterKey()
        if not GoldMonitorDB or not GoldMonitorDB.characters then
            print("|cffff0000[金币监控]|r 数据库未初始化")
            return
        end
        local d = GoldMonitorDB.characters[key]
        if d then
            print("|cff00ff00[金币监控]|r " .. key .. ":")
            print("  背包：" .. FormatGold(d.bagGold or 0))
            print("  总计：" .. FormatGold(d.totalGold or 0))
            print("  变化：" .. FormatGold(d.dailyChange or 0))
        else
            print("|cffff0000[金币监控]|r 无数据：" .. key)
        end
        if GoldMonitorDB.warbandBank and GoldMonitorDB.warbandBank.gold > 0 then
            print("|cff00ff00[金币监控]|r 战团银行：" .. FormatGold(GoldMonitorDB.warbandBank.gold))
        end
    elseif cmd == "export" then
        print("|cff00ff00[金币监控]|r === 数据导出 ===")
        for k, d in pairs(GoldMonitorDB.characters or {}) do
            if k ~= "__version" then
                print("  " .. k .. ": " .. FormatGold(d.bagGold or 0))
            end
        end
        if GoldMonitorDB.warbandBank then
            print("战团银行：" .. FormatGold(GoldMonitorDB.warbandBank.gold or 0))
        end
    elseif cmd == "testbank" then
        print("|cff00ff00[金币监控]|r 测试战团银行 API...")
        if C_Bank and C_Bank.FetchDepositedMoney then
            local s, r = pcall(function() return C_Bank.FetchDepositedMoney(2) end)
            print("  FetchDepositedMoney(2): success=" .. tostring(s) .. " result=" .. tostring(r))
        else
            print("  FetchDepositedMoney: API 不存在")
        end
        if GetGuildBankMoney then
            print("  GetGuildBankMoney: " .. tostring(GetGuildBankMoney()))
        end
        RecordGoldData("manual")
    elseif cmd == "help" then
        print("|cff00ff00[金币监控]|r 命令：status | export | testbank | reset | help")
    else
        SlashCmdList["GOLDMONITOR"]("help")
    end
end

print("|cff00ff00[金币监控]|r 已加载 v1.0.10")
