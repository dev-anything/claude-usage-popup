import getpass
import subprocess
import json
import requests
import time
import os
import tempfile
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import constants

class Agent():
    # 1. 생성자
    def __init__(self, name):
        if name == "claude":
            self.__credential = f"C:\\Users\\{getpass.getuser()}\\.claude\\.credentials.json"
            self.__agent_name = f"{name}-code"
            self.__agent_ver = subprocess.run(f"{name} --version", shell=True, capture_output=True, text=True).stdout.split(maxsplit=1)[0]
        elif name == "agy":
            self.__agent_name = name
           
    
    def get_token(self, type):
        with open(self.__credential, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data["claudeAiOauth"][f"{type}"]
    
    
     
    # 2. API 호출
    def api_call(self, url, method, header, body=None):
        response = requests.request(
            method.upper(),
            url,
            headers=header,
            data=body,
            timeout=10
        )
        
        response.raise_for_status()
        print("[SUCCESS] API call successed.")
        return response.json()
        
    
    # 2. 사용량 GET
    def get_usage(self):
        if self.__agent_name == "agy":
            output = subprocess.run([self.__agent_name, "usage"], shell=False, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW).stdout.split('\n')
            result = []
            for line in output:
                if "Gemini" in line:
                    parsed = line.split('\t')
                    remain = parsed[2].replace('%', '')
                    resets_at_ko = datetime.fromisoformat(parsed[-1]).astimezone(constants.KST)
                    resets_at = resets_at_ko.strftime("%d-%H:%M")
                    #result.append(parsed)
                    result.append(100 - int(remain))
                    result.append(resets_at)


            #remaining = output[5][0 : -1]
            
            #resets_at_utc = datetime.fromisoformat(output[6])
            #resets_at_ko = resets_at_utc.astimezone(ZoneInfo("Asia/Seoul"))
            #resets_at = resets_at_ko.strftime("%d-%H:%M")
            
            
            return result
        
        five_hour_usage = -1
        week_usage = -1
        
        try:
            header = {
                "Authorization": f"Bearer {self.get_token("accessToken")}",
                "User-Agent": f"{self.__agent_name}/{self.__agent_ver}",
                "Content-Type": "application/json",
                "anthropic-beta": "oauth-2025-04-20"
            }
            
            # 만료되기 30분 전에 갱신하기
            now = int(time.time() * 1000)
            expire = self.get_expires_time()
            
            #print(f"EXPIRE TIME: {expire}")
            #print(f"        NOW: {now}")
            #print(expire - now)
            
            if (expire - now < 1800000):
                print("[TRY] 30 min left. renewal trying...")
                self.renewal_access_token()
                print("[DONE] renewal process done.")
            
            
            
            
            
            print("[TRY] Trying to get usage...")
            response = self.api_call(
                constants.CLAUDE_GET_USAGE_URL,
                "get",
                header,
            )
            
        except requests.exceptions.HTTPError as e:
            if e.request.method == "GET":
                self.renewal_access_token()
                
                try:
                    header["Authorization"] = f"Bearer {self.get_token("accessToken")}"
                    response = self.api_call(
                        constants.CLAUDE_GET_USAGE_URL,
                        "get",
                        header
                    )
                    
                except requests.exceptions.HTTPError as e:
                    r = e.response
                    print(f"Get usage retry failed [{e.request.method}] ==> {r}")
        
        finally:
            five_hour_usage = response["five_hour"]["utilization"]
            week_usage = response["seven_day"]["utilization"]
            
            five_hour_resets_at_utc = response["five_hour"]["resets_at"]
            week_resets_at_utc = response["seven_day"]["resets_at"]
            
            five_hour_resets_at_kst = datetime.fromisoformat(five_hour_resets_at_utc).astimezone(constants.KST)
            week_resets_at_kst = datetime.fromisoformat(week_resets_at_utc).astimezone(constants.KST)
            
            five_hour_resets_at = five_hour_resets_at_kst.strftime("%d-%H:%M")
            week_resets_at = week_resets_at_kst.strftime("%d-%H:%M")
            
            return round(five_hour_usage), round(week_usage), five_hour_resets_at, week_resets_at
    
    # 4. 토큰 갱신하기
    def renewal_access_token(self):
        try:
            print("[TRY] Try to renew token...")
            header = {
                "Content-Type": "application/x-www-form-urlencoded"
            }
            
            body = {
                "grant_type": "refresh_token",
                "refresh_token": self.get_token("refreshToken"),
                "client_id": constants.CLAUDE_CLIENT_ID
            }
            
            response = self.api_call(
                constants.CLAUDE_TOKEN_RENEWAL_URL,
                "post",
                header,
                body
            )
            
            renew_time = int(time.time() * 1000)
            
            renewed = {
                "new_access_token": response["access_token"],
                "new_access_token_expired": response["expires_in"] * 1000,
                "new_refresh_token": response["refresh_token"],
                "new_refresh_token_expired": response["refresh_token_expires_in"] * 1000,
                "renewed_time_ms": renew_time
            }
            
            self.save_renewed_token(renewed)
            print("[SUCCESS] Renew token successed.")
        except requests.exceptions.HTTPError as e:
            r = e.response
            print(f"Token renew failed [{e.request.method}] ==> {r}")
            sys.exit(1)
        
        
            
        
    # 5. 토큰 저장
    def save_renewed_token(self, renewed):
        with open(self.__credential, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        data["claudeAiOauth"]["accessToken"] = renewed["new_access_token"]
        data["claudeAiOauth"]["refreshToken"] = renewed["new_refresh_token"]
        data["claudeAiOauth"]["expiresAt"] = renewed["renewed_time_ms"] + renewed["new_access_token_expired"]
        data["claudeAiOauth"]["refreshTokenExpiresAt"] = renewed["renewed_time_ms"] + renewed["new_refresh_token_expired"]

        dir_name = os.path.dirname(self.__credential)
        fd, tmp_path = tempfile.mkstemp(dir=dir_name, suffix=".tmp")
        
        
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            os.replace(tmp_path, self.__credential)
        except Exception:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            
            raise
    
    
    # 6. 만료시간 가져오기
    def get_expires_time(self):
        with open(self.__credential, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        expires_at = data["claudeAiOauth"]["expiresAt"]
        return expires_at