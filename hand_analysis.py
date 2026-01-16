# %%

import re

def extract_preflop(history):
    import re
    if "*** FLOP ***" in history:
        preflop = re.findall(rf'posts big blind \d+([\s\S]*?)\*\*\* [FS]', history)[0]     # preflop で all-in になった時は、*** FLOP *** の前に *** SHOW DOWN *** が入る  
    else:
        preflop = re.findall(rf'posts big blind \d+([\s\S]*? wins \d*)', history)[0] #\d*)', history)[0]
    return preflop

def extract_flop(history):
    if "*** FLOP ***" in history:
        if "*** TURN ***" in history:
            flop = re.findall(rf'(\*\*\* FLOP \*\*\*[\s\S]*?)\*\*\* [TS]', history)[0]      # flop で all-in になった時は、*** TURN *** の前に *** SHOW DOWN *** が入る
        else:
            flop = re.findall(rf'(\*\*\* FLOP \*\*\*[\s\S]*? wins \d*)', history)[0]
        return flop
    else:
        return False

def extract_turn(history):
    if "*** TURN ***" in history:
        if "*** RIVER ***" in history:
            turn = re.findall(rf'(\*\*\* TURN \*\*\*[\s\S]*?)\*\*\* [RS]', history)[0]      # turn で all-in になった時は、*** RIVER *** の前に *** SHOW DOWN *** が入る
        else:
            turn = re.findall(rf'(\*\*\* TURN \*\*\*[\s\S]*? wins \d*)', history)[0]
        return turn
    else:
        return False
    
def extract_river(history):
    if "*** RIVER ***" in history:
        river = re.findall(rf'(\*\*\* RIVER \*\*\*[\s\S]*? wins \d*)', history)[0]     # *** SHOW DOWN *** が river 以前で入ることもあるので、この記述
        return river
    else:
        return False


# VPIP を計算する
def vpip_add(history, player):
    # preflop 内でのそのプレイヤーのアクションが folds のみ、もしくは checks のみの場合は、VPIP にカウントしない
    preflop = extract_preflop(history)
    escape_player = re.escape(player)
    actions = re.findall(rf'{escape_player}: (.*?)\n', preflop)
    if actions == ["folds"] or actions == ["checks"]:
        return False
    else:
        return True

def calculate_vpip(histories: list, player: str):
    print(player)
    vpip = 0
    hands = 0
    if player == "TOMO()":
        print(player)
    for history in histories:
        if player in history:
            hands += 1
            if vpip_add(history, player):
                vpip += 1
        else:
            continue
    return round(vpip / hands * 100, 2), hands, int(vpip)

# for player in PLAYERS:
#     vpip, hands, hands_vpip = calculate_vpip(histories, player)
    #print(f'{player} の VPIP は {vpip} % です。(ハンド数合計: {hands})') 
    #print(f"{vpip}, {hands}, {hands_vpip}")


# 3bet 率を計算する
def three_bet_add(history, player):
    # 前に raise が入っているかどうか
    preflop = extract_preflop(history)
    raise_num = 0
    all_actions = re.findall(rf'(.*?): (.*?)\n', preflop)
    for action in all_actions:
        if "raises" in action[1]:
            raise_num += 1
            if action[0] == player:
                if raise_num == 1:      # そのプレイヤーが original raiser
                    return False
                elif raise_num == 2:    # そのプレイヤーが 3bettor
                    return True
                else:
                    return False        # そのプレイヤーが 4bet 以上している
    return False
    
def calculate_three_bet(histories: list, player: str):
    three_bet = 0
    hands = 0
    for history in histories:
        preflop = extract_preflop(history)
        all_actions = re.findall(rf'(.*?): (.*?)\n', preflop)
        raises = 0
        for action in all_actions:
            if action[0] == player and raises == 1:  # 2
                hands += 1
                #print(history)
                continue
            if "raises" in action[1]:
                raises += 1
        if three_bet_add(history, player):
            three_bet += 1
        else:
            continue
    if hands == 0:
        return 0, 0, 0
    else:
        return round(three_bet / hands * 100, 2), hands, int(three_bet)


# Fold to 3bet を計算する

def original_raiser(history):
    preflop = extract_preflop(history)
    actions = re.findall(rf'(.*?): (.*?)\n', preflop)
    for action in actions:
        if "raises" in action[1]:
            return action[0]
    return False

def last_aggressor(history):
    preflop = extract_preflop(history)
    actions = re.findall(rf'(.*?): (.*?)\n', preflop)
    agressor = ""
    for action in actions:
        if "raises" in action[1]:
            agressor = action[0]
    if agressor != "":
        return agressor
    else:
        return False

# 他のプレイヤーからの4betに対してのfoldは考慮していないので、4bet機能を実装したら編集
def calculate_fold_to_three_bet(histories: list, player: str):
    fold_to_three_bet = 0
    hands = 0
    for history in histories:
        preflop = extract_preflop(history)
        escape_player = re.escape(player)
        actions = re.findall(rf'{escape_player}: (.*?)[ \n]', preflop)
        if original_raiser(history) == player:
            if actions == ["raises", "folds"]:
                hands += 1
                fold_to_three_bet += 1
            elif actions in [ ["raises", "calls"], ["raises", "raises"] ] or len(actions) > 2:
                hands += 1
#    return fold_to_three_bet, hands, fold_to_three_bet
    if hands == 0:
        return 0, 0, 0
    else:
        return round(fold_to_three_bet / hands * 100, 2), hands, fold_to_three_bet
            

# 各ポジションに誰が座っているかを取得する
def get_position(history: str) -> dict:
    preaction = re.findall(r"([\s\S]*?)\*\*\* HOLE CARDS \*\*\*", history)[0]
    players = re.findall(r"seat \d*: (.*?) \(", preaction)
    positions = ["UTG", "HJ", "CO", "BTN"]
    additional_positions = ["UTG+1", "UTG+2", "LJ"]
    if 6 >= len(players) >= 3:
        positions = positions[-(len(players)-2):]
    elif len(players) == 2:
        positions = ["SB", "BB"]
    elif 9 >= len(players) >= 7:
        positions = ["UTG"] + additional_positions[:len(players)-6] + ["HJ", "CO", "BTN", "SB", "BB"]
    else:
        raise ValueError("プレイヤー数が不正です。(9人以下にしてください。)")
    sb_player = re.findall(r"(.*?): posts small blind", preaction)[0]
    bb_player = re.findall(r"(.*?): posts big blind", preaction)[0]
    position_dict = {sb_player: "SB", bb_player: "BB"}
    if len(players) >= 3:
        bb_player_index = players.index(bb_player)
        for i in range(len(players)-2):
            position_dict[players[(bb_player_index+1+i)%len(players)]] = positions[i]
    return position_dict

def get_stack(history: str) -> dict:
    stacks = re.findall(r"seat \d*: (.*?) \((.*?) in chips\)", history)
    dict_stack = {}
    for player_chip in stacks:
        dict_stack[player_chip[0]] = player_chip[1]
    return dict_stack

def get_winner(history: str) -> str:
    winner = re.findall(r"(.*): wins \d*", history)[0]
    return winner

def get_last_street(history: str) -> list:
    if extract_river(history):
        return ["flop", "turn", "river"]
    elif extract_turn(history):
        return ["flop", "turn"]
    elif extract_flop(history):
        return ["flop"]
    else:
        return []



# CB 頻度を計算する。

def cb_add(history, player):
    if extract_preflop(history) and last_aggressor(history) == player:  # original_raiser(history) == player and 
        if extract_flop(history):           # flop が開いた場合
            #hands += 1
            flop = extract_flop(history)
            escape_player = re.escape(player)
            if len(re.findall(rf'{escape_player}: (.*?)[ \n]', flop)) > 0:         # all-in の時。actionは表示されない。
                #print(player, flop)
                actions = re.findall(rf'{escape_player}: (.*?)[ \n]', flop)[0]     # flop での最初のアクションを取得
                if actions == "bets":
                    return True
            #elif actions == "calls" or actions == "raises":     # donk を打たれた時は対象ハンドから除外(最初のアクションについて見ているので、CB に続く 3bet はここにはカウントされない。)
                #hands -= 1
    else:
        return False

def donk_flop(history):
    if last_aggressor(history) != False and extract_flop(history):
        flop = extract_flop(history)
        #print(player, flop)
        if len(re.findall(rf'{last_aggressor(history)}: (.*?)[ \n]', flop)) > 0:         # all-in の時。actionは表示されない。
            action = re.findall(rf'{last_aggressor(history)}: (.*?)[ \n]', flop)[0]     # flop での最初のアクションを取得
            #print(action)
            if action in ["calls", "raises", "folds"]:
                return True
            else:
                return False
    else:
        return False

def calculate_cb(histories: list, player: str):
    cb = 0
    hands = 0
    for history in histories:
        if last_aggressor(history) == player and extract_flop(history):           # flop が開いた場合
            hands += 1
            if donk_flop(history):
                hands -= 1
        if cb_add(history, player):
            cb += 1
        else:
            continue
    if hands == 0:
        return 0, 0, 0
    else:
        return round(cb / hands * 100, 2), hands, int(cb)



def extract_street_survivor(street):
    survivors = []
    removed_actions = ["wins", "shows"]
    if street:  
        players = list(set(re.findall(r"(.*?): .*?", street)))
        for player in players:
            escape_player = re.escape(player)
            actions = re.findall(rf"{escape_player}: (.*?)[ \n]", street)
            for removed_action in removed_actions:
                if removed_action in actions:
                    actions.remove(removed_action)
            #print(street, "\n", player, actions)
            #if actions[-1] in ["checks", "calls", "bets", "raises"]:
            if "folds" not in actions:
                survivors.append(player)
        if len(survivors) >= 2:
            return survivors
        else:
            return []
    return []
    

# PFR を計算する

def calculate_pfr(histories: list, player: str):
    hands = 0
    pfr = 0
    for history in histories:
        preflop = extract_preflop(history)
        escape_player = re.escape(player)
        actions_hero = re.findall(rf'{escape_player}: (.*?)[ \n]', preflop)
        if len(actions_hero) > 0:
            hands += 1
            if "raises" in actions_hero:
                if "wins" in actions_hero:
                    pfr += 1
                elif player in extract_street_survivor(preflop):
                    pfr += 1
        else:
            continue
    if hands == 0:
        return 0, 0, 0
    else:
        return round(pfr / hands * 100, 2), hands, int(pfr)
#print("PFR", calculate_pfr(histories, "sigma"))


# WTSD を計算する 
# フロップに参加した上でshow downまで到達する割合

def calculate_wtsd_wdsd(histories: list, player: str):
    wtsd = 0
    wdsd = 0
    hands = 0
    for history in histories:
        if extract_flop(history):
            preflop = extract_preflop(history)
            if player in extract_street_survivor(preflop):
                hands += 1
                river = extract_river(history)
                if river and player in extract_street_survivor(river):
                    wtsd += 1
                    #print(river+"\n")
                    if player + ": wins " in history:   # chop になった場合も含めるので
                        wdsd += 1
                        #print(player, history+"\n")         
        else:
            continue
    if hands == 0:
        return 0, 0, 0, 0, 0
    elif wtsd == 0:
        return round(wtsd / hands * 100, 2), hands, int(wtsd), 0, 0
    else:
        return round(wtsd / hands * 100, 2), hands, int(wtsd), round(wdsd / int(wtsd) * 100, 2), wdsd

print("スタッツ計算完了!!")
# %%
# 結果出力, コピペ用 
# VPIP, hands*vpip, 3bet, 3betChance, 3bet*3betChance, Fto3, Fto3Chance, Fto3*Fto3Chance

# for player in PLAYERS:
#     vpip, hands_vpip, vpip_num = calculate_vpip(histories, player)
#     pfr, hands_pfr, pfr_num = calculate_pfr(histories, player)
#     three_bet, hands_3b, three_bet_num = calculate_three_bet(histories, player)
#     fold_to_three_bet, hands_ft3, ft3_num = calculate_fold_to_three_bet(histories, player)
#     cb, hands_cb, cb_num = calculate_cb(histories, player)
#     wtsd, hands_wtsd, wtsd_num, wdsd, wdsd_num = calculate_wtsd_wdsd(histories, player)
#     output = f"{player}\t{N_MAX}\t{BB}\t\t\t\t{hands_vpip}\t{vpip}\t{vpip_num}\t{pfr}\t{hands_pfr}\t{pfr_num}\t{three_bet}\t{hands_3b}\t{three_bet_num}\t{fold_to_three_bet}\t{hands_ft3}\t{ft3_num}\t{cb}\t{hands_cb}\t{cb_num}\t{wtsd}\t{hands_wtsd}\t{wtsd_num}\t{wdsd}\t{wdsd_num}"
#     print(output)
#     with open (OUTPUT_PATH, "a") as f:
#         f.write(output + "\n")
# # %%
# output_df = pd.read_csv(OUTPUT_PATH, sep="\t", header=None)
# #print(output_df)

# ledger_df = pd.read_csv(LEDGER_PATH)

# ledger_df = ledger_df[["player_nickname", "player_id", "session_start_at", "session_end_at", "buy_in", "buy_out", "stack", "net"]]

# ledger_df = ledger_df.groupby("player_id").agg({
#     'player_nickname': 'first',
#     'net': 'sum',
#     }).reset_index()

# #output_df.iloc[:, 5] = output_df.iloc[:, 0].map(ledger_df.set_index('player_nickname')['net'])

# for target_name in ledger_df["player_nickname"]:
#     # 該当する行インデックスを取得
#     matching_indices = output_df.index[output_df.iloc[:, 0] == target_name]
#     # そのうち最初の行（1つだけ）に代入
#     if not matching_indices.empty:
#         first_idx = matching_indices[0]
#         score_value = ledger_df.set_index('player_nickname').loc[target_name, 'net']
#         output_df.iat[first_idx, 5] = score_value

# output_df.to_csv(OUTPUT_PATH.replace(".txt", "_copypaste.tsv"), sep='\t', index=False, header=False)

# print(output_df)
