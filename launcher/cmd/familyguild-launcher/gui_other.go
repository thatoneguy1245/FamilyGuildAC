// SPDX-License-Identifier: MIT
//go:build !windows

package main

const hasGUI = false

func attachConsole() {}
func runGUI(string)  {}
