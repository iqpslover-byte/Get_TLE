#!/bin/bash
# SATCAT の新着（_new_satcat.md）を Issue で知らせる＝GitHub がメールを送る。引数＝宛先の名前
# 立ててすぐ閉じる（知らせるのが目的）。★Actions から立てないと自分に通知されない
set -e
gh label create satcat --color 1D76DB --description "SATCATの新着" --force
title=$(head -1 _new_satcat.md)
tail -n +2 _new_satcat.md > body_satcat.md
printf '\n@%s\n' "$1" >> body_satcat.md
url=$(gh issue create --title "$title" --body-file body_satcat.md --label satcat)
echo "$url"
gh issue close "$url" --comment "お知らせのみ（自動）"
