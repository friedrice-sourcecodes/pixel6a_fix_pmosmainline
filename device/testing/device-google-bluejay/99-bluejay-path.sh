# Include the directories containing apk and other administration commands.
case ":$PATH:" in
	*:/usr/sbin:*) ;;
	*) PATH="$PATH:/usr/sbin" ;;
esac
case ":$PATH:" in
	*:/sbin:*) ;;
	*) PATH="$PATH:/sbin" ;;
esac
export PATH
